"""`python -m codetrace_server status`: is everything all right? For people, and for a program that watches (it ends with 1 if not)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .db import Dispute, Job, Project, User, sessions

LATE = 300  # seconds. No job should wait longer
FAILING = 0.2  # part of the jobs of one kind


def show() -> int:
    with sessions()() as db:
        lines, problems = report(db, datetime.now(UTC))
    print("\n".join([*lines, "", *(f"PROBLEM: {text}" for text in problems)] if problems else [*lines, "", "Everything is all right."]))
    return 1 if problems else 0


def report(db: Session, now: datetime) -> tuple[list[str], list[str]]:
    """Lines to read, and problems. Only numbers, nothing about a person."""
    lines = [f"Accounts: {db.scalar(select(func.count()).select_from(User))}, projects: {db.scalar(select(func.count()).select_from(Project))}"]
    problems = []
    for queue in ("online", "offline"):
        open_jobs = Job.queue == queue, Job.state.in_(("waiting", "running"))
        number, first = db.execute(select(func.count(), func.min(Job.ready)).where(*open_jobs)).one()
        late = (now - first).total_seconds() if first else 0
        lines.append(f"Jobs for the {queue} worker: {number} open" + (f", the oldest since {late:.0f} seconds" if number else ""))
        if late > LATE:
            problems.append(f"The {queue} worker is too slow, or it doesn't run.")
    took = func.extract("epoch", Job.ended - Job.created)
    done = (
        select(Job.kind, func.count(), func.count().filter(Job.state == "failed"),
               func.percentile_cont(0.5).within_group(took), func.percentile_cont(0.95).within_group(took))
        .where(Job.ended > now - timedelta(days=1)).group_by(Job.kind).order_by(Job.kind)
    )
    lines.append("The last 24 hours, from the click to the result:")
    for kind, number, failed, middle, slow in db.execute(done):
        lines.append(f"  {kind:<9} {number:>5} done, {failed} failed. Half took less than {middle:.1f} s, 95 of 100 less than {slow:.1f} s")
        if number >= 10 and failed / number > FAILING:
            problems.append(f"{failed} of {number} jobs of the kind {kind} failed.")
    disputes = select(Dispute.wrong, func.count()).where(Dispute.created > now - timedelta(days=30)).group_by(Dispute.wrong)
    found = dict(db.execute(disputes).all())
    lines.append(f"Users disagreed in 30 days: with a fact or solution {found.get('fact', 0)}, with a mark {found.get('verdict', 0)}")
    return lines, problems
