"""Progress, plan, decision log and resume check."""

from __future__ import annotations

import re
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta
from typing import Annotated

from codetrace.open_questions import CHOICES
from fastapi import APIRouter, Query
from pydantic import Field, StringConstraints
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from .. import progress
from ..db import Answer, Decision, Plan, Practice, Project, Question
from ..errors import Problem
from .common import Body, Db, MyProject, Ready
from .practice import history

router = APIRouter(prefix="/projects/{project_id}")
LONG = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]
NUMBER = re.compile(r"\d+(?:[.,]\d+)?\s*(?:%|percent|x\b|times|k\b|ms\b|users|requests)|\b\d{3,}\b", re.IGNORECASE)
# What people write in a resume, and the names that the analyzer uses for it.
ALSO = {
    "MongoDB": ("MongoDB with Mongoose", "MongoDB"), "Mongoose": ("MongoDB with Mongoose",), "Node.js": ("Express",), "JWT": ("JSON Web Tokens",),
    "Postgres": ("PostgreSQL",), "Spring Boot": ("Spring",), "NextJS": ("Next.js",), "ExpressJS": ("Express",), "ReactJS": ("React",),
    "Tailwind": ("Tailwind CSS",), "React Query": ("TanStack Query",),
}
# Often claimed, but nothing that the analyzer looks for. So it says that it can't tell.
BEHIND = ("PostgreSQL", "Postgres", "MySQL", "SQLite", "MongoDB", "Redis")  # often used through another library, so that only the settings name them
UNKNOWN = ("Docker", "Kubernetes", "Kafka", "RabbitMQ", "GraphQL", "TypeScript", "WebSocket", "AWS", "Azure", "GCP", "CI/CD", "Microservices",
           "Elasticsearch", "Machine Learning", "TensorFlow", "PyTorch", "OAuth", "PayPal", "Firebase", "Angular", "Vue")


class Decided(Body):
    topic: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    reason: LONG = ""
    option: LONG = ""
    drawback: LONG = ""


class Planned(Body):
    interview: date
    minutes: int = Field(ge=10, le=600)


class Claims(Body):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]


@router.get("/progress")
def show_progress(project: Ready, db: Db, ahead: Annotated[int, Query(ge=-840, le=840)] = 0) -> dict:
    """`ahead`: how many minutes the clock of the user is ahead of UTC. An answer belongs to the day that the user had."""
    known, now = history(db, project), datetime.now(UTC)
    skills, files, routes = defaultdict(list), defaultdict(list), defaultdict(list)
    questions = db.execute(select(Question.id, Question.skill, Question.about).where(Question.project_id == project.id)).all()
    for number, skill, about in questions:
        skills[skill].append(str(number))
        for item in about:
            if item.startswith("route::"):
                routes[item].append(str(number))
        for path in {item.split("::")[0] for item in about if "::" in item and not item.startswith("route::")}:
            files[path].append(str(number))
    total = progress.coverage({"all": [str(q.id) for q in questions]}, known, now)[0]
    day = func.date(func.timezone("UTC", Answer.answered) + timedelta(minutes=ahead)).label("day")
    days = db.execute(
        select(day, func.count(), func.count().filter(Answer.right)).join(Practice)
        .where(Practice.project_id == project.id, Answer.right.is_not(None)).group_by("day").order_by("day")
    )
    done = func.count().filter(Answer.state == "done")
    latest = db.execute(select(Practice, func.count(), done).join(Answer).where(Practice.project_id == project.id)
                        .group_by(Practice.id).order_by(Practice.created.desc()).limit(10))
    return {
        "total": total, "skills": progress.coverage(skills, known, now), "files": progress.coverage(files, known, now),
        "routes": progress.coverage(routes, known, now), "days": [{"day": day, "answers": answers, "right": right} for day, answers, right in days],
        "practices": [{"id": p.id, "mode": p.mode, "created": p.created, "questions": total, "done": done} for p, total, done in latest],
    }


@router.get("/plan")
def show_plan(project: Ready, db: Db, today: Annotated[date | None, Query()] = None) -> dict:
    """`today` comes from the browser, because the server can be in another time zone."""
    plan = db.get(Plan, project.id)
    if not plan:
        return {"interview": None, "minutes": None, "days": []}
    here = datetime.now(UTC).date()
    today = today if today and abs((today - here).days) <= 1 else here
    known, now = history(db, project), datetime.now(UTC)
    left, again = {"quiz": 0, "open": 0}, 0
    for number, form in db.execute(select(Question.id, Question.form).where(Question.project_id == project.id)):
        rank = progress.wanted(known.get(str(number)), now)
        left[form] += rank == 1
        again += rank == 0
    done = db.scalar(select(func.count()).select_from(Answer).join(Practice)
                     .where(Practice.project_id == project.id, Answer.answered >= datetime.now(UTC) - timedelta(hours=16)))
    return {"interview": plan.interview, "minutes": plan.minutes, "answered_today": done,
            "days": progress.plan(today, plan.interview, plan.minutes, left, again)}


@router.put("/plan")
def save_plan(planned: Planned, project: Ready, db: Db) -> dict:
    ahead = (planned.interview - datetime.now(UTC).date()).days
    if not -1 <= ahead <= 366:
        raise Problem(422, "Choose a day within the next year.")
    values = {"interview": planned.interview, "minutes": planned.minutes}
    db.execute(insert(Plan).values(project_id=project.id, **values).on_conflict_do_update(index_elements=["project_id"], set_=values))
    db.commit()
    return show_plan(project, db)


@router.get("/decisions")
def decisions(project: MyProject, db: Db) -> list[dict]:
    found = db.scalars(select(Decision).where(Decision.project_id == project.id).order_by(Decision.topic))
    return [{"topic": d.topic, "reason": d.reason, "option": d.option, "drawback": d.drawback, "updated": d.updated} for d in found]


@router.put("/decisions")
def decide(decided: Decided, project: MyProject, db: Db) -> dict:
    """What isn't sent stays as it is, because a lesson asks only for the reason. An empty entry deletes it."""
    sent, old = decided.model_fields_set - {"topic"}, db.get(Decision, (project.id, decided.topic))
    values = {name: getattr(old if old and sent and name not in sent else decided, name) for name in ("reason", "option", "drawback")}
    if not any(values.values()):
        db.query(Decision).filter_by(project_id=project.id, topic=decided.topic).delete()
    else:
        if not old and db.scalar(select(func.count()).select_from(Decision).where(Decision.project_id == project.id)) >= 100:
            raise Problem(409, "100 decisions are enough for one project.")
        db.execute(insert(Decision).values(project_id=project.id, topic=decided.topic, **values)
                   .on_conflict_do_update(index_elements=["project_id", "topic"], set_={**values, "updated": datetime.now(UTC)}))
    db.commit()
    return {"topic": decided.topic, **values}


@router.post("/claims")
def check_claims(claims: Claims, project: Ready, db: Db) -> list[dict]:
    """Compare each line of a resume with what the analyzer found. Nothing is stored."""
    overview = db.scalar(select(Project.overview).where(Project.id == project.id))
    lines = [line.strip(" \t-•*·") for line in claims.text.splitlines()]
    return [check_line(line, overview) for line in lines if line][:30]


def check_line(line: str, overview: dict) -> dict:
    used = {t["name"]: t for t in overview["technologies"]}
    languages = {name.lower() for name in overview["summary"]["languages"]}
    notes = []
    for name in sorted({name for name, _ in CHOICES.values()} | set(ALSO), key=len, reverse=True):
        if not says(line, name) or any(name.lower() in n["name"].lower() for n in notes):
            continue
        found = next((used[n] for n in ALSO.get(name, (name,)) if n in used), None)
        if found:
            place = found["evidence"][0]
            notes.append({"name": name, "kind": "found", "text": f"Found in {found['files']} file{'s' if found['files'] > 1 else ''}, for example {place['path']}:{place['line']}."})
        elif name in BEHIND:
            notes.append({"name": name, "kind": "unknown", "text": "No package for it was found. It can also stand in the settings, or be used through another library. Know where it is."})
        else:
            notes.append({"name": name, "kind": "missing", "text": "Not found in the code. Be ready to show where it is, or leave it out."})
    for name in ("Python", "JavaScript", "TypeScript", "Java"):
        if says(line, name):
            there = name.lower() in languages
            notes.append({"name": name, "kind": "found" if there else "missing", "text": "Found." if there else "No file in this language was found."})
    notes += [{"name": n, "kind": "unknown", "text": "CodeTrace doesn't look for this. Know where it is in your project."}
              for n in UNKNOWN if says(line, n) and not any(n == note["name"] for note in notes)]
    notes += [{"name": n, "kind": "number", "text": "Code can't prove a number. Know how you measured it."} for n in dict.fromkeys(m.group().strip() for m in NUMBER.finditer(line))]
    return {"line": line, "notes": notes}


def says(line: str, name: str) -> bool:
    return bool(re.search(rf"(?<![\w.]){re.escape(name)}(?![\w])", line, re.IGNORECASE))
