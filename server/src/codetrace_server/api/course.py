"""The course of one project: its lessons, flashcards, chapter tests, the tutor, interview preparation and revision.

The course isn't stored. It is put together from the map of the project each time, which takes a few milliseconds. Only what the user did with it is
stored, as one row for each lesson, card and question. A key that the course doesn't have is refused, so nobody can fill the table.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from codetrace.course import Course, Material, tutor
from codetrace.course.build import QUIZ_SKILLS
from codetrace.course.prepare import LEVELS, Preparation
from codetrace.course.revision import revision
from fastapi import APIRouter, Depends, Query
from pydantic import Field, StringConstraints
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from .. import jobs, limits
from ..db import Decision, File, Mark, Project, Question, Talk
from ..errors import NotFound, Problem
from ..progress import PAUSES
from .common import Body, Db, Me, Ready
from .practice import ai_of, used_up

router = APIRouter(prefix="/projects/{project_id}")
PASSED = 0.7  # of a chapter test
UNDERSTOOD = 0.5  # of the questions in one lesson. Below that, it should be read again
TALKS_A_DAY, MOST_TALKS = 150, 500
NAME = Annotated[str, StringConstraints(max_length=80)]
KEY = Annotated[str, StringConstraints(max_length=160)]


class Card(Body):
    key: KEY
    known: bool


class Check(Body):
    key: KEY
    choice: int = Field(ge=0, le=20)
    chapter: NAME = ""  # of the test that is going on


class Read(Body):
    done: bool


class Ask(Body):
    lesson: NAME
    form: Literal["", "simpler", "again", "another", "why", "inside", "steps", "before"] = ""
    question: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] = ""


# --- the course and what was done ---------------------------------------


def course_of(project: Ready, db: Db) -> Course:
    overview = db.scalar(select(Project.overview).where(Project.id == project.id))
    questions = db.scalars(select(Question.body).where(Question.project_id == project.id, Question.form == "open", Question.kind.in_(("request", "page"))).order_by(Question.key))
    decisions = db.scalars(select(Decision).where(Decision.project_id == project.id))

    def file(path: str) -> dict | None:
        row = db.execute(select(File.path, File.text, File.symbols, File.steps).where(File.project_id == project.id, File.path == path)).one_or_none()
        return dict(row._mapping) if row else None

    return Course(Material(project.name, overview, list(questions), file, {d.topic: {"reason": d.reason, "option": d.option, "drawback": d.drawback} for d in decisions}))


Mine = Annotated[Course, Depends(course_of)]


def marks_of(db: Session, project: Project) -> dict[str, Mark]:
    """As they are in the database now, also the ones that this request has just changed."""
    return {m.key: m for m in db.scalars(select(Mark).where(Mark.project_id == project.id).execution_options(populate_existing=True))}


def remember(db: Session, project: Project, key: str, kind: str, right: bool | None, given: dict | None = None, *, pause: bool = True) -> Mark:
    """One more time. What was right comes back later and later, what was wrong comes back tomorrow."""
    db.execute(select(Project.id).where(Project.id == project.id).with_for_update())  # two clicks at once count one after the other
    now, old = datetime.now(UTC), db.get(Mark, (project.id, key), populate_existing=True)
    box = old.box if old else 0
    if not right:
        box = 0
    elif box == 0 or not old or not old.due or now >= old.due - timedelta(hours=12):  # five times in a row are one repetition, not five
        box += 1
    values = {"kind": kind, "right": right, "box": box, "seen": (old.seen if old else 0) + 1, "given": given, "at": now,
              "due": now + timedelta(days=PAUSES[min(max(box, 1), len(PAUSES)) - 1]) if pause and right is not None else None}
    db.execute(insert(Mark).values(project_id=project.id, key=key, **values).on_conflict_do_update(index_elements=["project_id", "key"], set_=values))
    return Mark(project_id=project.id, key=key, **values)


def state_of(mark: Mark | None) -> str:
    """Of a card or question: new, again (wrong, or long ago), or known."""
    if not mark or mark.right is None:
        return "new"
    return "known" if mark.right and mark.due and mark.due > datetime.now(UTC) else "again"


def standing(course: Course, lesson: str, marks: dict[str, Mark]) -> dict:
    """A lesson is done when it was read, each card was turned once, and most of its questions were right. Reading alone isn't learning."""
    content, mark = course.content(lesson), marks.get(f"lesson:{lesson}")
    cards = [marks.get(c["key"]) for c in content["cards"]]
    checks = [marks[c["key"]] for c in content["checks"] if c["key"] in marks]
    joined = [m for m in marks.values() if m.kind == "check" and (m.given or {}).get("lesson") == lesson and m not in checks]  # from chapter tests
    right, answered = sum(bool(m.right) for m in (*checks, *joined)), len(checks) + len(joined)
    read, turned = bool(mark and mark.right), sum(bool(c) for c in cards)
    if answered >= 2 and right < UNDERSTOOD * answered:
        state = "again"
    elif read and turned == len(cards) and len(checks) == len(content["checks"]):
        state = "done"
    else:
        state = "started" if mark or turned or checks else "new"
    return {"state": state, "read": read, "cards": [turned, len(cards)], "known": sum(state_of(c) == "known" for c in cards), "checks": [len(checks), len(content["checks"])], "right": right, "answered": answered,
            "at": mark.at if mark else None}


@router.get("/course")
def outline(course: Mine, project: Ready, db: Db) -> dict:
    marks, chapters = marks_of(db, project), course.outline()
    path, last = [], None
    for chapter in chapters:
        for lesson in chapter["lessons"]:
            lesson |= standing(course, lesson["id"], marks)
            if lesson["at"] and (not last or lesson["at"] > last["at"]):
                last = lesson
        test = marks.get(f"test:{chapter['id']}")
        core = [x for x in chapter["lessons"] if x["core"]] or chapter["lessons"]
        chapter |= {"done": sum(x["state"] == "done" for x in core), "total": len(core), "result": result(course, test) if test else None}
        chapter["complete"] = chapter["done"] == chapter["total"] and (not chapter["test"] or bool(chapter["result"] and chapter["result"]["passed"]))
        if chapter["id"] != "library":
            path += chapter["lessons"]
    cards = [state_of(marks.get(c["key"])) for c in course.cards()]
    answered = [m for m in marks.values() if m.kind == "check"]
    unfinished = [x for x in path if x["state"] != "done"]
    # Go on where the last visit ended. What is optional can wait.
    resume = last if last and last["state"] != "done" and last in path else next((x for x in unfinished if x["core"]), next(iter(unfinished), None))
    weak = sorted((x for x in path if x["answered"] > x["right"]), key=lambda x: x["right"] / x["answered"])
    return {
        "chapters": chapters, "next": resume and {"id": resume["id"], "title": resume["title"], "state": resume["state"]},
        "lessons": {"done": sum(x["state"] == "done" for x in path if x["core"]), "total": sum(x["core"] for x in path)},
        "cards": {"total": len(cards), "known": cards.count("known"), "again": cards.count("again")},
        "checks": {"answered": len(answered), "right": sum(bool(m.right) for m in answered)},
        "weak": [{"id": x["id"], "title": x["title"], "right": x["right"], "answered": x["answered"]} for x in weak[:6]],
    }


@router.get("/course/{lesson}")
def read(lesson: NAME, course: Mine, project: Ready, me: Me, db: Db) -> dict:
    found = known(course, lesson)
    marks, content, order = marks_of(db, project), course.content(lesson), [x.id for x in course.path()]
    place = order.index(lesson) if lesson in order else -1
    near = [course.lessons[order[n]] if place >= 0 and 0 <= n < len(order) else None for n in (place - 1, place + 1)]
    chapter = next(c for c in course.outline() if any(x["id"] == lesson for x in c["lessons"]))
    return {
        "id": lesson, "title": found.title, "gist": found.gist, "minutes": found.minutes, "core": found.core, "standing": standing(course, lesson, marks),
        "chapter": {k: chapter[k] for k in ("id", "title", "test")} | {"lessons": [x["id"] for x in chapter["lessons"]]},
        "before": near[0] and {"id": near[0].id, "title": near[0].title}, "after": near[1] and {"id": near[1].id, "title": near[1].title, "chapter": near[1].chapter},
        "blocks": content["blocks"], "cards": [{**c, "state": state_of(marks.get(c["key"]))} for c in content["cards"]],
        "checks": [shown(c, marks.get(c["key"])) for c in content["checks"]],
        "buttons": [{"id": form, "text": text, "ready": bool(tutor.prepared(course, lesson, form))} for form, text in tutor.BUTTONS], "ai": bool(ai_of(db, me, project)),
    }


def known(course: Course, lesson: str) -> object:
    if lesson not in course.lessons:
        raise NotFound
    return course.lessons[lesson]


def shown(check: dict, mark: Mark | None) -> dict:
    """The solution is only included once the question was answered."""
    found = {k: v for k, v in check.items() if k not in ("answer", "reasons", "evidence")}
    if mark:
        found |= {"answer": check["answer"], "reasons": check["reasons"], "evidence": check.get("evidence", []), "given": (mark.given or {}).get("choice"), "right": mark.right}
    return found


@router.put("/course/{lesson}")
def opened(lesson: NAME, given: Read, course: Mine, project: Ready, db: Db) -> dict:
    """Called when a lesson is opened, and again when it was read to the end."""
    known(course, lesson)
    old = db.get(Mark, (project.id, f"lesson:{lesson}"))
    remember(db, project, f"lesson:{lesson}", "lesson", True if given.done or (old and old.right) else None, pause=False)
    db.commit()
    return standing(course, lesson, marks_of(db, project))


# --- cards --------------------------------------------------------------


@router.get("/cards")
def cards(course: Mine, project: Ready, db: Db) -> list[dict]:
    marks = marks_of(db, project)
    return [{**c, "title": course.lessons[c["lesson"]].title, "chapter": course.lessons[c["lesson"]].chapter, "state": state_of(mark := marks.get(c["key"])), "box": mark.box if mark else 0}
            for c in course.cards()]


@router.post("/cards")
def turn(card: Card, course: Mine, project: Ready, db: Db) -> dict:
    lesson = card.key.split(":")[1] if card.key.count(":") == 2 else ""
    if lesson not in course.lessons or not any(c["key"] == card.key for c in course.content(lesson)["cards"]):
        raise NotFound
    mark = remember(db, project, card.key, "card", card.known)
    db.commit()
    return {"state": state_of(mark), "box": mark.box, "standing": standing(course, lesson, marks_of(db, project))}


# --- questions and chapter tests ----------------------------------------


@router.post("/checks")
def answer(check: Check, course: Mine, project: Ready, db: Db) -> dict:
    """Right or wrong, and the reason for each option. In a test, each question can be answered once."""
    question = computed(db, course, project, check.chapter, check.key) if check.key.startswith("quiz:") else course.find(check.key)
    if not question:
        raise NotFound
    if check.choice >= len(question["options"]):
        raise Problem(422, "Please choose an answer.")
    right = check.choice == question["answer"]
    if check.chapter:
        db.execute(select(Project.id).where(Project.id == project.id).with_for_update())
        test = db.get(Mark, (project.id, f"test:{check.chapter}"), populate_existing=True)
        if not test or check.key not in test.given["keys"]:
            raise NotFound
        if check.key in test.given["answers"]:
            raise Problem(409, "This question is already answered.")
        test.given = {**test.given, "answers": {**test.given["answers"], check.key: check.choice}, "right": test.given["right"] + right}
        if len(test.given["answers"]) == len(test.given["keys"]):
            test.right = test.given["right"] >= PASSED * len(test.given["keys"])
            test.at = datetime.now(UTC)
    mark = remember(db, project, check.key, "check", right, {"choice": check.choice, "lesson": question["lesson"]})
    db.commit()
    return {**shown(question, mark), "again": None if right else {"id": question["lesson"], "title": course.lessons[question["lesson"]].title} if question["lesson"] in course.lessons else None}


def computed(db: Session, course: Course, project: Project, chapter: str, key: str) -> dict | None:
    body = db.scalar(select(Question.body).where(Question.project_id == project.id, Question.form == "quiz", Question.key == key.removeprefix("quiz:")))
    return course.from_quiz(chapter, body) if body and chapter in QUIZ_SKILLS else None


def result(course: Course, test: Mark) -> dict:
    """How the last test of a chapter went, and what to read again."""
    given = test.given
    total, answered = len(given["keys"]), len(given["answers"])
    return {"total": total, "answered": answered, "right": given["right"], "finished": answered == total, "passed": bool(test.right), "times": given["times"], "best": given["best"], "at": test.at}


@router.get("/tests/{chapter}")
def test(chapter: NAME, course: Mine, project: Ready, db: Db) -> dict:
    found = one_of(course, chapter)
    mark = db.get(Mark, (project.id, f"test:{chapter}"), populate_existing=True)
    about = {"chapter": {"id": chapter, "title": found["title"]}, "lessons": [{"id": x["id"], "title": x["title"]} for x in found["lessons"]]}
    if not mark:
        return {**about, "questions": [], "result": None, "again": []}
    marks, questions, wrong = marks_of(db, project), [], []
    for key in mark.given["keys"]:
        question = computed(db, course, project, chapter, key) if key.startswith("quiz:") else course.find(key)
        if question:
            choice = mark.given["answers"].get(key)
            questions.append(shown(question, Mark(given={"choice": choice}, right=choice == question["answer"]) if choice is not None else None))
            if choice is not None and choice != question["answer"]:
                wrong.append(question["lesson"])
    again = [course.lessons[i] for i in dict.fromkeys(wrong) if i in course.lessons]
    return {**about, "questions": questions, "result": result(course, mark), "again": [{"id": x.id, "title": x.title, "state": standing(course, x.id, marks)["state"]} for x in again]}


@router.post("/tests/{chapter}", status_code=201)
def begin(chapter: NAME, course: Mine, project: Ready, db: Db) -> dict:
    """A new test, or the one that isn't finished."""
    one_of(course, chapter)
    db.execute(select(Project.id).where(Project.id == project.id).with_for_update())
    old = db.get(Mark, (project.id, f"test:{chapter}"), populate_existing=True)
    if not old or len(old.given["answers"]) == len(old.given["keys"]):
        marks = marks_of(db, project)
        seen = {m.key for m in marks.values() if m.kind == "check"}
        skill = QUIZ_SKILLS.get(chapter, ("", ""))[0]
        bodies = db.scalars(select(Question.body).where(Question.project_id == project.id, Question.form == "quiz", Question.skill == skill).order_by(func.random()).limit(40)) if skill else ()
        quiz = sorted((q for body in bodies if (q := course.from_quiz(chapter, body))), key=lambda q: q["key"] in seen)
        asked = course.test(chapter, {k for k in seen if not marks[k].right}, seen, quiz)
        before = old.given if old else {"times": 0, "best": 0, "right": 0, "keys": [1]}
        best = max(before["best"], round(before["right"] / len(before["keys"]) * 100))
        remember(db, project, f"test:{chapter}", "test", None, {"keys": [q["key"] for q in asked], "answers": {}, "right": 0, "times": before["times"] + 1, "best": best}, pause=False)
        db.commit()
    return test(chapter, course, project, db)


def one_of(course: Course, chapter: str) -> dict:
    found = next((c for c in course.outline() if c["id"] == chapter and c["test"]), None)
    if not found:
        raise NotFound
    return found


# --- the tutor ----------------------------------------------------------


@router.get("/talks")
def talks(lesson: Annotated[NAME, Query()], project: Ready, db: Db) -> list[dict]:
    found = db.scalars(select(Talk).where(Talk.project_id == project.id, Talk.lesson == lesson).order_by(Talk.created, Talk.id).limit(200))
    return [{"id": t.id, "question": t.question, "form": t.form, "state": t.state, "reply": t.reply, "served_by": t.served_by, "error": t.error} for t in found]


@router.post("/talks", status_code=201)
def ask(asked: Ask, course: Mine, project: Ready, me: Me, db: Db) -> dict:
    """The prepared explanation comes first. An AI is asked when it was already shown, or for a question in the user's own words."""
    known(course, asked.lesson)
    question = asked.question or dict(tutor.BUTTONS).get(asked.form, "")
    if not question:
        raise Problem(422, "Please write a question.")
    limits.limit(db, f"talk:{me.id}", TALKS_A_DAY, limits.DAY, "That was a lot of questions for one day. Please go on tomorrow.")
    if db.scalar(select(func.count()).select_from(Talk).where(Talk.project_id == project.id)) >= MOST_TALKS:
        raise Problem(409, "There are many questions in this project. Please clear the talk in a lesson that you have finished.")
    before = list(db.scalars(select(Talk).where(Talk.project_id == project.id, Talk.lesson == asked.lesson, Talk.state == "done").order_by(Talk.created.desc()).limit(40)))[::-1]
    used = {t.form for t in before}
    form = "" if asked.question else asked.form
    talk = Talk(id=uuid.uuid4(), project_id=project.id, lesson=asked.lesson, question=question, form=form, state="done", reply=[], served_by="lesson", error="")
    if form and form not in used:
        talk.reply = tutor.prepared(course, asked.lesson, form)
    if not talk.reply:
        whose = ai_of(db, me, project)
        problem = used_up(db, me, whose) if whose else "The AI is off for this project. You can allow it in its settings."
        if problem:
            talk.reply = tutor.without_ai(course, asked.lesson, form, question, used, problem)
        else:
            turns = [{"question": t.question, "reply": t.reply} for t in before]
            files = db.execute(select(File.path, File.symbols).where(File.project_id == project.id)).all()
            names = tutor.names_of(course, [s["name"].split(".")[-1] for _, symbols in files for s in symbols], [path for path, _ in files])
            earlier = [" ".join(p["text"] for p in t["reply"]) for t in turns[-6:]]
            talk.state, talk.served_by = "waiting", ""
            talk.material = {"text": tutor.material(course, asked.lesson, question, turns), "names": names, "earlier": earlier}
            jobs.add(db, "tutor", me.id, project.id, talk.id)
    db.add(talk)
    db.commit()
    return {"id": talk.id, "question": talk.question, "form": talk.form, "state": talk.state, "reply": talk.reply, "served_by": talk.served_by, "error": ""}


@router.delete("/talks", status_code=204)
def forget(lesson: Annotated[NAME, Query()], project: Ready, db: Db) -> None:
    db.execute(delete(Talk).where(Talk.project_id == project.id, Talk.lesson == lesson))
    db.commit()


# --- interview preparation and revision ---------------------------------


@router.get("/prepare")
def prepare(course: Mine, project: Ready, db: Db) -> dict:
    marks, categories = marks_of(db, project), Preparation(course).outline()
    for category in categories:
        for question in category["questions"]:
            mark = marks.get(f"prep:{question['id']}")
            question["ready"] = mark.right if mark else None
    return {"categories": categories, "levels": LEVELS}


@router.get("/prepare/{question}")
def one_question(question: NAME, course: Mine, project: Ready, db: Db) -> dict:
    preparation = Preparation(course)
    order = list(preparation.questions)
    if question not in order:
        raise NotFound
    mark, place = db.get(Mark, (project.id, f"prep:{question}")), order.index(question)
    near = [preparation.questions[order[n]] if 0 <= n < len(order) else None for n in (place - 1, place + 1)]
    return {**preparation.questions[question], "ready": mark.right if mark else None, "before": near[0] and {k: near[0][k] for k in ("id", "prompt")}, "after": near[1] and {k: near[1][k] for k in ("id", "prompt")}}


@router.put("/prepare/{question}")
def ready(question: NAME, given: Read, course: Mine, project: Ready, db: Db) -> dict:
    if question not in Preparation(course).questions:
        raise NotFound
    remember(db, project, f"prep:{question}", "prep", given.done, pause=False)
    db.commit()
    return {"ready": given.done}


@router.get("/revision")
def last_minute(course: Mine, project: Ready, db: Db) -> dict:
    marks = marks_of(db, project)
    hard = [c for c in course.cards() if (m := marks.get(c["key"])) and not m.right]
    return {**revision(Preparation(course)), "hard": hard[:20]}
