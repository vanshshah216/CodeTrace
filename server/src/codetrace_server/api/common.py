"""Who is asking, and what belongs to them. Every route that touches a project goes through here."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, Request
from pydantic import BaseModel, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session, defer

from ..config import settings
from ..db import Answer, Login, Practice, Project, Question, User, session
from ..errors import NotFound, Problem
from ..security import fingerprint

Db = Annotated[Session, Depends(session)]


class Body(BaseModel):
    """What a request may contain. PostgreSQL can't store a null character, so no text has one."""

    @field_validator("*", mode="before")
    @classmethod
    def no_null(cls, value: object) -> object:
        if isinstance(value, str) and "\0" in value:
            raise ValueError("null character")
        return value


def cookie_name() -> str:
    """With `__Host-`, the browser makes sure that no other address can set it."""
    return "__Host-codetrace" if settings().secure else "codetrace"


def current_user(request: Request, db: Db) -> User:
    token = request.cookies.get(cookie_name(), "")
    user = token and db.scalar(select(User).join(Login).where(Login.token == fingerprint(token), Login.expires > datetime.now(UTC)))
    if not user:
        raise Problem(401, "Please log in.")
    request.state.user = user.id
    return user


Me = Annotated[User, Depends(current_user)]


def my_project(project_id: uuid.UUID, me: Me, db: Db) -> Project:
    project = db.scalar(select(Project).options(defer(Project.overview)).where(Project.id == project_id, Project.user_id == me.id))
    if not project:
        raise NotFound
    return project


def my_ready_project(project: Annotated[Project, Depends(my_project)]) -> Project:
    if project.state != "ready":
        raise Problem(409, "This project isn't analyzed yet.")
    return project


def my_practice(practice_id: uuid.UUID, me: Me, db: Db) -> Practice:
    practice = db.scalar(select(Practice).join(Project).where(Practice.id == practice_id, Project.user_id == me.id))
    if not practice:
        raise NotFound
    return practice


def my_answer(answer_id: uuid.UUID, me: Me, db: Db) -> Answer:
    """Locked until the request ends, so that two clicks at once can't count twice."""
    mine = select(Answer).join(Practice).join(Project).where(Answer.id == answer_id, Project.user_id == me.id)
    answer = db.scalar(mine.with_for_update(of=Answer))
    if not answer:
        raise NotFound
    return answer


def my_question(question_id: uuid.UUID, me: Me, db: Db) -> Question:
    question = db.scalar(select(Question).join(Project).where(Question.id == question_id, Project.user_id == me.id).with_for_update(of=Question))
    if not question:
        raise NotFound
    return question


MyProject = Annotated[Project, Depends(my_project)]
Ready = Annotated[Project, Depends(my_ready_project)]
MyPractice = Annotated[Practice, Depends(my_practice)]
MyAnswer = Annotated[Answer, Depends(my_answer)]
MyQuestion = Annotated[Question, Depends(my_question)]


def address(request: Request) -> str:
    """Of the caller. Each proxy of ours adds one entry at the end, and everything before could be invented."""
    entries = [e.strip() for e in ",".join(request.headers.getlist("x-forwarded-for")).split(",") if e.strip()]
    trusted = settings().proxies
    return entries[-trusted] if trusted and len(entries) >= trusted else (request.client.host if request.client else "unknown")
