"""The tables. Everything that belongs to a user or project disappears with it (`ON DELETE CASCADE`)."""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from datetime import date, datetime
from functools import cache

from sqlalchemy import CheckConstraint, ForeignKey, Index, LargeBinary, Text, UniqueConstraint, create_engine, func, text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker
from sqlalchemy.types import DateTime

from .config import settings


class Base(DeclarativeBase):
    type_annotation_map = {  # noqa: RUF012
        str: Text, datetime: DateTime(timezone=True), dict: JSONB, list: JSONB, bytes: LargeBinary,
    }


def key() -> Mapped[uuid.UUID]:
    return mapped_column(primary_key=True, default=uuid.uuid4)


def now() -> Mapped[datetime]:
    return mapped_column(server_default=func.now())


def belongs(table: str, **more) -> Mapped[uuid.UUID]:
    return mapped_column(ForeignKey(f"{table}.id", ondelete="CASCADE"), **more)


class User(Base):
    __tablename__ = "users"
    id: Mapped[uuid.UUID] = key()
    name: Mapped[str]
    name_key: Mapped[str] = mapped_column(unique=True)  # in small letters, so that Ada and ada are one person
    password: Mapped[str]  # argon2id
    recovery: Mapped[str]  # hash of the recovery code
    created: Mapped[datetime] = now()


class Login(Base):
    __tablename__ = "logins"
    token: Mapped[str] = mapped_column(primary_key=True)  # hash of the cookie
    user_id: Mapped[uuid.UUID] = belongs("users", index=True)
    created: Mapped[datetime] = now()
    expires: Mapped[datetime]


class AiKey(Base):
    __tablename__ = "ai_keys"
    user_id: Mapped[uuid.UUID] = belongs("users", primary_key=True)
    service: Mapped[str]
    sealed: Mapped[bytes | None]  # only the online worker can open it
    created: Mapped[datetime] = now()


class Project(Base):
    __tablename__ = "projects"
    id: Mapped[uuid.UUID] = key()
    user_id: Mapped[uuid.UUID] = belongs("users", index=True)
    name: Mapped[str]
    source: Mapped[str]  # zip, github
    url: Mapped[str] = mapped_column(default="")
    state: Mapped[str] = mapped_column(default="waiting")  # waiting, downloading, analyzing, ready, failed
    error: Mapped[str] = mapped_column(default="")
    ai_allowed: Mapped[bool] = mapped_column(default=False)
    overview: Mapped[dict | None]
    created: Mapped[datetime] = now()
    __table_args__ = (CheckConstraint("state in ('waiting', 'downloading', 'analyzing', 'ready', 'failed')", name="project_state"),)


class Upload(Base):
    __tablename__ = "uploads"
    project_id: Mapped[uuid.UUID] = belongs("projects", primary_key=True)
    data: Mapped[bytes]


class File(Base):
    __tablename__ = "files"
    id: Mapped[uuid.UUID] = key()
    project_id: Mapped[uuid.UUID] = belongs("projects")
    path: Mapped[str]
    language: Mapped[str]
    lines: Mapped[int]
    test: Mapped[bool]
    text: Mapped[str]  # without secrets
    symbols: Mapped[list]
    steps: Mapped[list] = mapped_column(server_default=text("'[]'"))  # what the lines do, in plain words
    __table_args__ = (UniqueConstraint("project_id", "path"),)


class Question(Base):
    __tablename__ = "questions"
    id: Mapped[uuid.UUID] = key()
    project_id: Mapped[uuid.UUID] = belongs("projects")
    key: Mapped[str]  # the same question keeps its key when a project is imported again
    form: Mapped[str]  # quiz, open
    kind: Mapped[str]
    skill: Mapped[str]
    level: Mapped[int]
    prompt: Mapped[str]
    about: Mapped[list[str]] = mapped_column(ARRAY(Text))  # routes and functions
    body: Mapped[dict]  # everything else, with the answer
    explanation: Mapped[dict | None]
    __table_args__ = (UniqueConstraint("project_id", "key"),)


class Practice(Base):
    __tablename__ = "practices"
    id: Mapped[uuid.UUID] = key()
    project_id: Mapped[uuid.UUID] = belongs("projects", index=True)
    mode: Mapped[str]  # one of `MODES` in api/practice.py
    created: Mapped[datetime] = now()


class Answer(Base):
    """A question in a practice, and later what the user said."""

    __tablename__ = "answers"
    id: Mapped[uuid.UUID] = key()
    practice_id: Mapped[uuid.UUID] = belongs("practices")
    question_id: Mapped[uuid.UUID] = belongs("questions", index=True)
    position: Mapped[int]
    state: Mapped[str] = mapped_column(default="asked")  # asked, grading, follow-up, self, done, failed
    given: Mapped[dict | None]  # {"choice": [0, 2]} or {"text": "..."}
    marks: Mapped[list | None]  # one for each fact
    follow_ups: Mapped[list] = mapped_column(default=list)  # [{"fact", "text", "reply"}]
    score: Mapped[float | None]  # 0 to 1
    right: Mapped[bool | None]
    marked_by: Mapped[str] = mapped_column(default="")  # code, self, or the AI service
    better: Mapped[dict | None]  # how it could be said in an interview
    error: Mapped[str] = mapped_column(default="")
    answered: Mapped[datetime | None]
    __table_args__ = (
        UniqueConstraint("practice_id", "position"),
        CheckConstraint("state in ('asked', 'grading', 'follow-up', 'self', 'done', 'failed')", name="answer_state"),
    )


class Dispute(Base):
    __tablename__ = "disputes"
    answer_id: Mapped[uuid.UUID] = belongs("answers", primary_key=True)
    fact: Mapped[int] = mapped_column(primary_key=True)  # -1: the whole quiz question
    wrong: Mapped[str]  # fact, verdict
    created: Mapped[datetime] = now()


class Decision(Base):
    __tablename__ = "decisions"
    project_id: Mapped[uuid.UUID] = belongs("projects", primary_key=True)
    topic: Mapped[str] = mapped_column(primary_key=True)
    reason: Mapped[str] = mapped_column(default="")
    option: Mapped[str] = mapped_column(default="")
    drawback: Mapped[str] = mapped_column(default="")
    updated: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())


class Mark(Base):
    """What the user did with one lesson, card, question, chapter test or interview question of the course. The course itself isn't stored."""

    __tablename__ = "marks"
    project_id: Mapped[uuid.UUID] = belongs("projects", primary_key=True)
    key: Mapped[str] = mapped_column(primary_key=True)  # such as `card:http:1f0c...`. Only keys that the course of this project has
    kind: Mapped[str]
    right: Mapped[bool | None]  # a lesson is done, a card is known, an answer was right, a test was passed
    box: Mapped[int] = mapped_column(default=0)  # how many times in a row
    seen: Mapped[int] = mapped_column(default=1)
    given: Mapped[dict | None]  # what was chosen
    at: Mapped[datetime] = now()
    due: Mapped[datetime | None]
    __table_args__ = (CheckConstraint("kind in ('lesson', 'card', 'check', 'test', 'prep')", name="mark_kind"),)


class Talk(Base):
    """One question to the tutor, inside one lesson, and the reply."""

    __tablename__ = "talks"
    id: Mapped[uuid.UUID] = key()
    project_id: Mapped[uuid.UUID] = belongs("projects")
    lesson: Mapped[str]
    question: Mapped[str]
    form: Mapped[str] = mapped_column(default="")  # which button, or empty for a question of their own
    state: Mapped[str] = mapped_column(default="waiting")  # waiting, done, failed
    material: Mapped[dict | None]  # what the AI gets to see: {"text", "names", "earlier"}. Gone as soon as there is a reply
    reply: Mapped[list] = mapped_column(default=list)  # paragraphs as {"text", "basis"}
    served_by: Mapped[str] = mapped_column(default="")  # lesson, or the AI service
    error: Mapped[str] = mapped_column(default="")
    created: Mapped[datetime] = now()
    __table_args__ = (Index("talks_of", "project_id", "lesson", "created"), CheckConstraint("state in ('waiting', 'done', 'failed')", name="talk_state"))


class Plan(Base):
    __tablename__ = "plans"
    project_id: Mapped[uuid.UUID] = belongs("projects", primary_key=True)
    interview: Mapped[date]
    minutes: Mapped[int]  # a day


class Job(Base):
    __tablename__ = "jobs"
    id: Mapped[int] = mapped_column(primary_key=True)
    queue: Mapped[str]  # online, offline
    kind: Mapped[str]  # download, analyze, grade, explain, tutor, better
    user_id: Mapped[uuid.UUID] = belongs("users", index=True)
    project_id: Mapped[uuid.UUID] = belongs("projects", index=True)
    about: Mapped[uuid.UUID | None]  # the answer, question or talk
    state: Mapped[str] = mapped_column(default="waiting")  # waiting, running, done, failed
    tries: Mapped[int] = mapped_column(default=0)
    ready: Mapped[datetime] = now()  # not before
    borrowed: Mapped[datetime | None]  # until then, it belongs to a worker
    worker: Mapped[str] = mapped_column(default="")
    created: Mapped[datetime] = now()
    ended: Mapped[datetime | None]
    __table_args__ = (Index("jobs_open", "queue", "ready", postgresql_where=text("state in ('waiting', 'running')")),)


class Rate(Base):
    """How often something happened in one stretch of time."""

    __tablename__ = "rates"
    key: Mapped[str] = mapped_column(primary_key=True)
    start: Mapped[datetime] = mapped_column(primary_key=True)
    count: Mapped[int]


@cache
def sessions() -> sessionmaker[Session]:
    engine = create_engine(settings().database, pool_pre_ping=True, hide_parameters=True, pool_size=10, max_overflow=10, pool_timeout=10,
                           connect_args={"connect_timeout": 5, "options": "-c statement_timeout=30000 -c lock_timeout=10000"})
    return sessionmaker(engine, expire_on_commit=False)


def session() -> Iterator[Session]:
    """One for each request. What isn't committed is undone."""
    with sessions()() as db:
        yield db
