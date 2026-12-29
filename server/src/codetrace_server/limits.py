"""How often somebody may do something. The counters are in the database, so every copy of the server sees them."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from .db import Rate
from .errors import Problem

DAY = 86_400


def count(db: Session, key: str, seconds: int) -> int:
    """Add one, and return how often it happened in this stretch of time. It is saved at once, even if the request fails later."""
    start = datetime.fromtimestamp(datetime.now(UTC).timestamp() // seconds * seconds, UTC)
    added = insert(Rate).values(key=key, start=start, count=1)
    added = added.on_conflict_do_update(index_elements=["key", "start"], set_={"count": Rate.count + 1}).returning(Rate.count)
    number = db.execute(added).scalar_one()
    db.commit()
    return number


def limit(db: Session, key: str, most: int, seconds: int, text: str) -> None:
    if count(db, key, seconds) > most:
        raise Problem(429, text)


def tidy(db: Session) -> None:
    db.execute(delete(Rate).where(Rate.start < datetime.now(UTC) - timedelta(days=2)))
