"""The job queue. A worker borrows a job for a short time. If the worker dies, the time runs out and the job is free again."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from .config import LIMITS
from .db import Job
from .errors import Problem

BORROWED = timedelta(seconds=60)
TRIES = 3
QUEUES = {"download": "online", "analyze": "offline", "grade": "online", "explain": "online", "tutor": "online", "better": "online"}


def add(db: Session, kind: str, user_id: uuid.UUID, project_id: uuid.UUID, about: uuid.UUID | None = None) -> None:
    """Not committed here: the job appears together with everything else that the caller saves, or not at all."""
    mine = func.count().filter(Job.user_id == user_id)
    waiting, waiting_mine = db.execute(select(func.count(), mine).where(Job.state.in_(("waiting", "running")))).one()
    if waiting_mine >= LIMITS.waiting_each:
        raise Problem(429, "Please wait until your other answers and imports are done.")
    if waiting >= LIMITS.waiting_jobs:
        raise Problem(503, "Too many people are using CodeTrace right now. Please try again in a few minutes.")
    db.add(Job(queue=QUEUES[kind], kind=kind, user_id=user_id, project_id=project_id, about=about))


def borrow(db: Session, queue: str, worker: str) -> Job | None:
    """The oldest free job. `SKIP LOCKED` lets two workers ask at the same moment without getting the same one."""
    now = datetime.now(UTC)
    free = or_(Job.state == "waiting", (Job.state == "running") & (Job.borrowed < now))
    chosen = select(Job.id).where(Job.queue == queue, free, Job.ready <= now).order_by(Job.ready, Job.id).limit(1).with_for_update(skip_locked=True)
    job = db.scalar(
        update(Job).where(Job.id == chosen.scalar_subquery())
        .values(state="running", tries=Job.tries + 1, borrowed=now + BORROWED, worker=worker).returning(Job)
    )
    db.commit()
    return job


def extend(db: Session, job: Job) -> bool:
    """False if the job no longer belongs to this worker."""
    mine = update(Job).where(Job.id == job.id, Job.worker == job.worker, Job.tries == job.tries, Job.state == "running")
    done = db.execute(mine.values(borrowed=datetime.now(UTC) + BORROWED)).rowcount == 1
    db.commit()
    return done


def end(db: Session, job: Job, state: str) -> bool:
    """Part of the caller's transaction. Another worker may have taken over in the meantime, and then nothing may be saved."""
    mine = update(Job).where(Job.id == job.id, Job.worker == job.worker, Job.tries == job.tries, Job.state == "running")
    return db.execute(mine.values(state=state, ended=datetime.now(UTC), borrowed=None)).rowcount == 1


def later(db: Session, job: Job) -> None:
    """Try again, after a longer pause each time."""
    mine = update(Job).where(Job.id == job.id, Job.worker == job.worker, Job.tries == job.tries, Job.state == "running")
    db.execute(mine.values(state="waiting", borrowed=None, ready=datetime.now(UTC) + timedelta(seconds=5 * 4**job.tries)))
