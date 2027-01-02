"""The end of an interview: what held, what was missing, and which lessons help with it."""

from __future__ import annotations

from collections import Counter

from fastapi import APIRouter
from sqlalchemy import select

from .. import grading
from ..db import Answer, Project, Question
from .common import Db, MyPractice
from .course import course_of

router = APIRouter()
# The lessons that prepare for a kind of question. Only those that this project has are shown.
LESSONS = {
    "pitch": ("your-project",), "request": ("your-way", "http", "middleware"), "page": ("your-tour", "components", "effects"), "change": ("your-way", "your-failures"),
    "choice": ("your-decisions",), "technology": ("your-decisions",), "design": ("your-parts", "your-limits", "scaling"), "idea": (),
}
MOST = 5


@router.get("/practices/{practice_id}/summary")
def summary(practice: MyPractice, db: Db) -> dict:
    rows = db.execute(select(Answer, Question).join(Question).where(Answer.practice_id == practice.id).order_by(Answer.position)).all()
    course = course_of(db.get(Project, practice.project_id), db)
    titles = {lesson.title: lesson.id for lesson in course.lessons.values()}
    strong, areas, missing, wrong, counted = [], {}, [], [], []
    for answer, question in rows:
        if answer.score is None:
            continue
        counted.append(answer.score)
        if answer.right:
            strong.append({"prompt": question.prompt, "score": answer.score})
            continue
        facts = grading.facts_of(question.body) if question.form == "open" else []
        marks = answer.marks or []
        # "createOrder calls it" means nothing without its question, so the two stay together.
        for verdict, kept in (("missing", missing), ("contradicted", wrong)):
            if found := [fact["text"] for fact, mark in zip(facts, marks, strict=False) if mark["verdict"] == verdict]:
                kept.append({"prompt": question.prompt, "facts": found[:3], "more": len(found[3:])})
        # "Idea: Modules: ..." and "the database: PostgreSQL" name the lesson themselves.
        named = [titles[name] for about in question.about for name in (about.removeprefix("Idea: "), about.partition(": ")[2]) if name in titles]
        for name in dict.fromkeys([*named, *(i for i in LESSONS.get(question.kind, ()) if i in course.lessons)]):
            area = areas.setdefault(name, {"id": name, "title": course.lessons[name].title, "questions": []})
            area["questions"].append(question.prompt)
    score = sum(counted) / len(counted) if counted else None
    return {
        "questions": len(rows), "counted": len(counted), "right": len(strong), "score": score,
        "skills": [{"skill": skill, "asked": n, "right": sum(bool(a.right) for a, q in rows if q.skill == skill)} for skill, n in Counter(q.skill for a, q in rows if a.score is not None).most_common()],
        "strong": strong[:MOST], "missing": missing[:MOST], "wrong": wrong[:MOST],
        "prepare": sorted(areas.values(), key=lambda a: -len(a["questions"]))[:MOST],
        "level": max((q.level for a, q in rows if a.right), default=0),
    }
