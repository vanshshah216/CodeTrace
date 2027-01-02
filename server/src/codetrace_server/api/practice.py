"""Quizzes and interviews: ask, answer, follow up, object, explain."""

from __future__ import annotations

import random
import uuid
from collections import defaultdict
from datetime import UTC, datetime
from typing import Annotated, Literal

from codetrace.grade import MAX_ANSWER, harder
from codetrace.open_questions import OpenQuestion
from codetrace.quiz import pick
from fastapi import APIRouter
from pydantic import Field, StringConstraints
from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, defer

from .. import grading, included, jobs, limits, progress
from ..config import LIMITS, settings
from ..db import AiKey, Answer, Dispute, Practice, Project, Question
from ..errors import Problem
from .common import Body, Db, Me, MyAnswer, MyPractice, MyQuestion, Ready

router = APIRouter()
MODES = {
    "quiz": ("quiz", ()),
    "open": ("open", ("request", "page", "change", "choice")),
    "interview": ("open", ("pitch", "request", "page", "change", "choice", "design", "technology")),
    # Four styles of a mock interview. Within each one, the questions get harder.
    "mock-basic": ("open", ("pitch", "page", "technology", "choice")),
    "mock-technical": ("open", ("pitch", "request", "page", "technology", "design")),
    "mock-deep": ("open", ("request", "change", "design", "idea")),
    "mock-scenario": ("open", ("change", "design")),
    "design": ("open", ("design",)),
    "technology": ("open", ("technology",)),
    "ideas": ("open", ("idea",)),
    "introduction": ("open", ("pitch",)),
    "weak": ("", ()),
}
EXPLAINABLE = ("request", "page", "change")
STEP = 10  # between positions, so that a harder question fits in
TEXT = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_ANSWER)]


class Wanted(Body):
    mode: Literal["quiz", "open", "interview", "mock-basic", "mock-technical", "mock-deep", "mock-scenario", "design", "technology", "ideas", "introduction", "weak"]
    count: int = Field(5, ge=1, le=20)
    skill: Annotated[str, StringConstraints(max_length=40)] = ""
    about: Annotated[str, StringConstraints(max_length=2000)] = ""  # a file, function, route, technology or lesson


class Given(Body):
    choice: list[Annotated[int, Field(ge=0, le=20)]] | None = Field(None, max_length=20)
    text: TEXT | None = None


class Reply(Body):
    text: Annotated[str, StringConstraints(strip_whitespace=True, max_length=MAX_ANSWER)]


class Marks(Body):
    verdicts: list[Literal["stated", "contradicted", "missing", "can't tell"]] = Field(max_length=30)


class Objection(Body):
    fact: int = Field(ge=-1, le=30)
    wrong: Literal["fact", "verdict"]


def history(db: Session, project: Project) -> dict[str, progress.State]:
    """The state of every question that was answered. What the user disputes doesn't count."""
    rows = db.execute(
        select(Answer.question_id, Answer.right, Answer.answered).join(Practice)
        .where(Practice.project_id == project.id, Answer.right.is_not(None)).order_by(Answer.answered)
    )
    return progress.states([(str(question), right, answered) for question, right, answered in rows])


@router.post("/projects/{project_id}/practices", status_code=201)
def start(wanted: Wanted, project: Ready, me: Me, db: Db) -> dict:
    limits.limit(db, f"practice:{me.id}", LIMITS.practices_a_day, limits.DAY, "You practised a lot today. Please go on tomorrow.")
    form, kinds = MODES[wanted.mode]
    pool = select(Question).options(defer(Question.body), defer(Question.explanation)).where(Question.project_id == project.id)
    if form:
        pool = pool.where(Question.form == form)
    if kinds:
        pool = pool.where(Question.kind.in_(kinds))
    if wanted.skill:
        pool = pool.where(Question.skill == wanted.skill)
    if wanted.about:
        # `about` holds routes and functions, and a function starts with its file.
        single = func.unnest(Question.about).column_valued("single")
        fits = or_(single == wanted.about, func.starts_with(single, wanted.about + "::"), single.endswith(": " + wanted.about, autoescape=True))
        pool = pool.where(select(single).where(fits).exists())
    known, now, seen = history(db, project), datetime.now(UTC), shown(db, project)
    groups: dict[tuple[int, int], list[Question]] = defaultdict(list)
    for question in db.scalars(pool.order_by(Question.key)):
        need = progress.wanted(known.get(str(question.id)), now)
        if need == 0 or wanted.mode != "weak":
            # A question that was shown but not answered is still new. The ones that nobody has seen yet go first.
            groups[need, seen.get(question.id, 0) if need else 0].append(question)
    # "Tell me about this project" is how real interviews begin, however often it went well.
    first = [q for group in groups.values() for q in group if q.kind == "pitch"][:1] if wanted.mode in ("interview", "mock-basic", "mock-technical") else []
    again = [q for q in groups.pop((0, 0), []) if q not in first]
    rest = [[q for q in groups[key] if q not in first] for key in sorted(groups)]
    chosen = first + (mixed if wanted.mode.startswith("mock-") else choose)(again, rest, wanted.count - len(first))
    if not chosen:
        text = "Nothing is weak or due right now." if wanted.mode == "weak" else "No question fits. Nothing about this could be proven well enough."
        raise Problem(404, text)
    practice = Practice(project_id=project.id, mode=wanted.mode)
    db.add(practice)
    db.flush()
    db.add_all(Answer(practice_id=practice.id, question_id=q.id, position=(n + 1) * STEP) for n, q in enumerate(chosen))
    db.commit()
    return {"id": practice.id}


def shown(db: Session, project: Project) -> dict[uuid.UUID, int]:
    """How often each question was asked, answered or not."""
    rows = select(Answer.question_id, func.count()).join(Practice).where(Practice.project_id == project.id).group_by(Answer.question_id)
    return {question: number for question, number in db.execute(rows)}


def choose(again: list[Question], others: list[list[Question]], count: int) -> list[Question]:
    """Up to half of the places go to weak and due questions, the rest to the others in their order. Easy ones come first."""
    seed = random.SystemRandom().randrange(1 << 30)
    chosen = pick(again, (count + 1) // 2 if any(others) else count, seed)
    for group in (*others, again):
        chosen += pick([q for q in group if q not in chosen], count - len(chosen), seed)
    return sorted(chosen, key=lambda q: q.level)


def mixed(again: list[Question], others: list[list[Question]], count: int) -> list[Question]:
    """For an interview: each kind of question in turn, because nobody asks about five requests in a row."""
    order, chosen = [*choose(again, [], len(again))[: (count + 1) // 2], *(q for group in others for q in choose([], [group], len(group)))], []
    while len(chosen) < count and len(chosen) < len(order):
        left = [q for q in order if q not in chosen]
        used = [q.kind for q in chosen]
        chosen.append(min(left, key=lambda q: used.count(q.kind)))  # the first of the kind that came least often
    return sorted(chosen, key=lambda q: q.level)


@router.get("/practices/{practice_id}")
def read(practice: MyPractice, db: Db) -> dict:
    rows = db.execute(select(Answer, Question).join(Question).where(Answer.practice_id == practice.id).order_by(Answer.position)).all()
    disputes = {(d.answer_id, d.fact) for d in db.scalars(select(Dispute).join(Answer).where(Answer.practice_id == practice.id))}
    project = db.scalar(select(Project).options(defer(Project.overview)).where(Project.id == practice.project_id))
    return {
        "id": practice.id, "mode": practice.mode, "created": practice.created,
        "project": {"id": project.id, "name": project.name, "ai_allowed": project.ai_allowed},
        "answers": [show(answer, question, disputes) for answer, question in rows],
    }


def show(answer: Answer, question: Question, disputes: set) -> dict:
    """The solution is only included once the question is answered."""
    body = question.body
    found = {
        "id": answer.id, "question_id": question.id, "form": question.form, "kind": question.kind, "skill": question.skill, "level": question.level,
        "prompt": question.prompt, "state": answer.state, "given": answer.given, "right": answer.right, "score": answer.score,
        "marked_by": answer.marked_by, "error": answer.error,
    }
    if question.form == "quiz":
        found |= {"type": body["type"], "options": body["options"], "code": body["code"]}
        if answer.state == "done":
            found |= {"answer": body["answer"], "text": body["explanation"], "evidence": body["evidence"], "disputed": (answer.id, -1) in disputes}
        return found
    found["follow_ups"] = [{"text": f["text"], "reply": f["reply"]} for f in answer.follow_ups or []]
    if answer.state in ("self", "done", "failed"):
        found["facts"] = grading.facts_of(body)
        found["marks"] = answer.marks
        found["better"] = answer.better
        found["explainable"] = bool(body["code"]) and question.kind in EXPLAINABLE
    return found


@router.post("/answers/{answer_id}")
def give(given: Given, answer: MyAnswer, me: Me, db: Db) -> dict:
    question = db.get(Question, answer.question_id)
    if answer.state not in ("asked", "failed"):
        raise Problem(409, "This question is already answered.")
    if question.form == "quiz":
        choice, options = given.choice or [], len(question.body["options"])
        wrong_number = {"single": len(choice) != 1, "multi": not choice, "order": len(choice) != options}[question.body["type"]]
        if wrong_number or len(set(choice)) != len(choice) or max(choice) >= options:
            raise Problem(422, "Please choose an answer.")
        save(answer, grading.quiz(question.body, choice))
    else:
        if not given.text:
            raise Problem(422, "Please write an answer.")
        answer.given, answer.error = {"text": given.text}, ""
        answer.follow_ups, answer.marks = [], None
        ask_ai(db, me, answer)
    db.commit()
    return {"state": answer.state, "right": answer.right}


def ask_ai(db: Session, me: Me, answer: Answer) -> None:
    """Without an AI, without permission for this project, or after the limit of the day, the users mark their answers themselves."""
    project = db.scalar(select(Project).options(defer(Project.overview)).join(Practice).where(Practice.id == answer.practice_id))
    whose = ai_of(db, me, project)
    problem = used_up(db, me, whose) if whose else ""
    if whose and not problem:
        jobs.add(db, "grade", me.id, project.id, answer.id)
        answer.state = "grading"
    elif answer.marks:  # after a follow-up question. The marks of the first answer stay
        answer.state, answer.error = "done", f"Your last reply was not compared. {problem or 'The AI is off for this project.'}"
    else:
        answer.state, answer.error = "self", problem


def ai_of(db: Session, me: Me, project: Project) -> str:
    """Whose key is used: "own", "included", or "" if nothing may be sent."""
    if not project.ai_allowed:
        return ""
    if db.scalar(select(AiKey.service).where(AiKey.user_id == me.id)):
        return "own"
    return "included" if included.offered() else ""


def used_up(db: Session, me: Me, whose: str) -> str:
    """Counts one request, and says why there can't be one. This has to come before the job, because counting saves everything so far."""
    if whose == "own":
        return "That was a lot of AI for one day. It goes on tomorrow." if limits.count(db, f"ai:{me.id}", limits.DAY) > LIMITS.ai_a_day else ""
    if limits.count(db, f"included:{me.id}", limits.DAY) > settings().included_each:
        return "You used your share of the AI for today. It goes on tomorrow, or at once with a free key of your own in the settings."
    if limits.count(db, "included", limits.DAY) > settings().included_a_day:
        return "Everybody together used up the AI of this server for today. It goes on tomorrow, or at once with a free key of your own in the settings."
    return ""


@router.post("/answers/{answer_id}/follow-up")
def reply(given: Reply, answer: MyAnswer, me: Me, db: Db) -> dict:
    """An empty text skips the question."""
    if answer.state != "follow-up":
        raise Problem(409, "There is no open question.")
    if given.text:
        answer.follow_ups = [*answer.follow_ups[:-1], {**answer.follow_ups[-1], "reply": given.text}]
        ask_ai(db, me, answer)
    else:
        answer.follow_ups = answer.follow_ups[:-1]
        answer.state = "done"
    db.commit()
    return {"state": answer.state}


@router.post("/answers/{answer_id}/self")
def mark_yourself(answer: MyAnswer, db: Db) -> dict:
    """Show the facts instead of waiting for an AI."""
    if answer.state != "failed" or not answer.given:
        raise Problem(409, "This answer doesn't need it.")
    answer.state = "self"
    db.commit()
    return {"state": answer.state}


@router.post("/answers/{answer_id}/marks")
def mark(marks: Marks, answer: MyAnswer, db: Db) -> dict:
    question = db.get(Question, answer.question_id)
    if answer.state != "self" or question.form != "open":
        raise Problem(409, "This answer can't be marked by hand.")
    if len(marks.verdicts) != len(grading.facts_of(question.body)):
        raise Problem(422, "Please mark every point.")
    save(answer, grading.by_hand(question.body, marks.verdicts))
    db.commit()
    return {"state": answer.state, "right": answer.right}


@router.post("/answers/{answer_id}/disputes")
def dispute(objection: Objection, answer: MyAnswer, db: Db) -> dict:
    """It no longer counts, and the case is kept, so that wrong questions can be found and repaired."""
    question = db.get(Question, answer.question_id)
    if answer.state != "done":
        raise Problem(409, "Please answer first.")
    if question.form == "quiz":
        if objection.fact != -1:
            raise Problem(422, "This doesn't exist.")
        answer.right = answer.score = None
    else:
        marks = [dict(m) for m in answer.marks or []]
        if not 0 <= objection.fact < len(marks):
            raise Problem(422, "This doesn't exist.")
        marks[objection.fact]["disputed"] = True
        answer.marks = marks
        save(answer, grading.score(grading.read(marks, grading.expected(OpenQuestion.from_dict(question.body)))))
    values = {"answer_id": answer.id, "fact": objection.fact, "wrong": objection.wrong}
    db.execute(insert(Dispute).values(values).on_conflict_do_nothing())
    db.commit()
    return {"right": answer.right, "score": answer.score}


def save(answer: Answer, values: dict) -> None:
    for name, value in values.items():
        setattr(answer, name, value)


@router.post("/answers/{answer_id}/harder")
def go_deeper(answer: MyAnswer, db: Db) -> dict:
    """After a complete answer: what if one of the functions in it did nothing any more?"""
    question = db.get(Question, answer.question_id)
    if answer.state != "done" or answer.score != 1 or question.kind not in ("request", "page") or answer.position % STEP:
        raise Problem(409, "This is for complete answers.")
    asked = select(Answer.question_id).where(Answer.practice_id == answer.practice_id)
    pool = db.scalars(select(Question).where(Question.project_id == question.project_id, Question.kind == "change", Question.form == "open", Question.id.not_in(asked)))
    found = {q.key: q for q in pool}
    next_one = harder(OpenQuestion.from_dict(question.body), [OpenQuestion.from_dict(q.body) for q in found.values()])
    if not next_one:
        return {"added": False}
    added = insert(Answer).values(practice_id=answer.practice_id, question_id=found[next_one.id].id, position=answer.position + 1, state="asked",
                                  follow_ups=[], marked_by="", error="").on_conflict_do_nothing().returning(Answer.id)
    new = db.scalar(added)
    db.commit()
    return {"added": bool(new)}


@router.post("/answers/{answer_id}/better", status_code=202)
def improve(answer: MyAnswer, me: Me, db: Db) -> dict:
    """How it could be said in an interview. It is made only when somebody wants it, because each one costs a request."""
    if answer.better and "error" not in answer.better:
        return answer.better
    question = db.get(Question, answer.question_id)
    if answer.state != "done" or question.form != "open" or not (answer.given or {}).get("text"):
        raise Problem(409, "Please answer first.")
    project = db.scalar(select(Project).options(defer(Project.overview)).where(Project.id == question.project_id))
    whose = ai_of(db, me, project)
    if whose and not used_up(db, me, whose):
        answer.better = {"waiting": True}
        jobs.add(db, "better", me.id, project.id, answer.id)
    else:
        answer.better = grading.better_from_facts(question.body, answer)
    db.commit()
    return answer.better


@router.post("/questions/{question_id}/explanation", status_code=202)
def explain(question: MyQuestion, me: Me, db: Db) -> dict:
    done = question.explanation
    if done and "error" not in done:
        return done
    whose = ai_of(db, me, db.scalar(select(Project).options(defer(Project.overview)).where(Project.id == question.project_id)))
    if not whose:
        raise Problem(409, "An explanation needs an AI. Allow it for this project first.")
    if question.form != "open" or question.kind not in EXPLAINABLE or not question.body["code"]:
        raise Problem(422, "There is no code to explain here.")
    if reason := used_up(db, me, whose):
        raise Problem(429, reason)
    question.explanation = {"waiting": True}
    jobs.add(db, "explain", me.id, question.project_id, question.id)
    db.commit()
    return question.explanation


@router.get("/questions/{question_id}/explanation")
def explanation(question: MyQuestion) -> dict:
    return question.explanation or {}


