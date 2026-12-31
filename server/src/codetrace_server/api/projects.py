"""Import, read and delete projects."""

from __future__ import annotations

import asyncio
import re
import uuid
from collections.abc import Awaitable
from typing import Annotated

from codetrace.ingest import IngestError, github_archive
from codetrace.study import LESSONS
from fastapi import APIRouter, Query, Request, Response
from pydantic import StringConstraints
from sqlalchemy import func, insert, select
from sqlalchemy.orm import defer
from starlette.concurrency import run_in_threadpool

from .. import jobs, limits
from ..config import LIMITS
from ..db import File, Project, Question, Upload, sessions
from ..errors import NotFound, Problem
from .common import Body, Db, Me, MyProject, Ready, current_user

router = APIRouter(prefix="/projects")
NAME = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
_places = asyncio.Semaphore(3)  # each upload is held in memory
_uploading: set[uuid.UUID] = set()  # one at a time for each person
WAIT, UPLOAD = 30, 120  # seconds until a place is free, and for the upload itself


class Link(Body):
    url: Annotated[str, StringConstraints(max_length=300)]


class Change(Body):
    name: NAME | None = None
    ai_allowed: bool | None = None


def short(project: Project) -> dict:
    return {
        "id": project.id, "name": project.name, "source": project.source, "url": project.url, "state": project.state, "error": project.error,
        "ai_allowed": project.ai_allowed, "created": project.created,
    }


def check_room(db: Db, user_id: uuid.UUID) -> None:
    if db.scalar(select(func.count()).select_from(Project).where(Project.user_id == user_id)) >= LIMITS.projects:
        raise Problem(409, f"You can have {LIMITS.projects} projects. Delete one first.")
    limits.limit(db, f"import:{user_id}", LIMITS.imports_a_day, limits.DAY, "You imported many projects today. Please go on tomorrow.")


@router.get("")
def mine(me: Me, db: Db) -> list[dict]:
    found = db.execute(select(Project, Project.overview["summary"]).options(defer(Project.overview))
                       .where(Project.user_id == me.id).order_by(Project.created.desc()))
    return [{**short(project), "summary": summary} for project, summary in found]


@router.post("/github", status_code=202)
def from_github(link: Link, me: Me, db: Db) -> dict:
    try:
        name, _ = github_archive(link.url)
    except IngestError as error:
        raise Problem(422, str(error)) from None
    check_room(db, me.id)
    project = Project(user_id=me.id, name=name[:80], source="github", url=link.url.strip())
    db.add(project)
    db.flush()
    jobs.add(db, "download", me.id, project.id)
    db.commit()
    return short(project)


@router.post("/upload", status_code=202)
async def upload(request: Request, name: Annotated[NAME, Query()]) -> dict:
    """The body is the ZIP itself. It is only stored here. The offline worker opens it."""
    user_id = await run_in_threadpool(_allowed, request)
    if user_id in _uploading:
        raise Problem(409, "Another upload of yours is still running.")
    _uploading.add(user_id)
    try:
        await _in_time(_places.acquire(), WAIT, 503, "Many people are uploading right now. Please try again in a minute.")
        try:
            data = await _in_time(_read(request), UPLOAD, 408, "The upload took too long. Use a GitHub link, or leave out large folders.")
            return await run_in_threadpool(_store, user_id, re.sub(r"\.zip$", "", name, flags=re.IGNORECASE) or name, data)
        finally:
            _places.release()
    finally:
        _uploading.discard(user_id)


async def _in_time(work: Awaitable, seconds: float, status: int, text: str):
    """Somebody who sends one byte per minute must not keep the place of others."""
    try:
        return await asyncio.wait_for(work, seconds)
    except TimeoutError:
        raise Problem(status, text) from None


async def _read(request: Request) -> bytes:
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > LIMITS.upload_bytes:
            raise Problem(413, f"This file is larger than {LIMITS.upload_bytes // 1_000_000} MB. Leave out `node_modules` and other large folders.")
        if data[:2] != b"PK"[: len(data)]:
            break
    if not data.startswith(b"PK"):
        raise Problem(422, "This is not a ZIP file.")
    return bytes(data)


def _allowed(request: Request) -> uuid.UUID:
    with sessions()() as db:
        user = current_user(request, db)
        check_room(db, user.id)
        return user.id


def _store(user_id: uuid.UUID, name: str, data: bytes) -> dict:
    with sessions()() as db:
        project = Project(user_id=user_id, name=name, source="zip")
        db.add(project)
        db.flush()
        db.execute(insert(Upload).values(project_id=project.id, data=data))
        jobs.add(db, "analyze", user_id, project.id)
        db.commit()
        db.refresh(project)
        return short(project)


@router.get("/{project_id}")
def one(project: MyProject, db: Db) -> dict:
    overview = db.scalar(select(Project.overview).where(Project.id == project.id))
    counts = db.execute(select(Question.form, func.count()).where(Question.project_id == project.id).group_by(Question.form))
    return {**short(project), "overview": overview, "questions": {form: number for form, number in counts}}


@router.patch("/{project_id}")
def change(change: Change, project: MyProject, db: Db) -> dict:
    if change.name is not None:
        project.name = change.name
    if change.ai_allowed is not None:
        project.ai_allowed = change.ai_allowed
    db.commit()
    return short(project)


@router.delete("/{project_id}", status_code=204)
def remove(project: MyProject, db: Db) -> Response:
    db.delete(project)
    db.commit()
    return Response(status_code=204)


@router.get("/{project_id}/files")
def files(project: Ready, db: Db) -> list[dict]:
    found = db.execute(select(File.path, File.language, File.lines, File.test, func.jsonb_array_length(File.symbols)).where(File.project_id == project.id).order_by(File.path))
    return [{"path": path, "language": language, "lines": lines, "test": test, "symbols": symbols} for path, language, lines, test, symbols in found]


@router.get("/{project_id}/file")
def file(project: Ready, db: Db, path: Annotated[str, Query(max_length=2000)]) -> dict:
    found = db.scalar(select(File).where(File.project_id == project.id, File.path == path))
    if not found:
        raise NotFound
    return {"path": found.path, "language": found.language, "lines": found.lines, "test": found.test, "text": found.text,
            "symbols": found.symbols, "steps": found.steps}


@router.get("/{project_id}/lessons/{name}")
def lesson(project: Ready, name: str) -> dict:
    """The questions of a technology, with the points of a good answer, for reading. The lessons of the Learn pages are in ideas.py."""
    if name not in LESSONS:
        raise NotFound
    return {"questions": [{"prompt": prompt, "points": [point for point, _ in points]} for prompt, *points in LESSONS[name]["ask"]]}
