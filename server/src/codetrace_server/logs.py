"""One line of JSON for each event. No bodies, names, answers or keys."""

from __future__ import annotations

import json
import logging
import sys
import traceback
from datetime import UTC, datetime
from pathlib import Path

FIELDS = ("request", "method", "route", "status", "ms", "user", "job", "kind", "place")


class Lines(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        line = {"time": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"), "level": record.levelname.lower(),
                "from": record.name, "text": record.getMessage()}
        line |= {name: getattr(record, name) for name in FIELDS if hasattr(record, name)}
        if record.exc_info and record.exc_info[1]:
            line["place"] = place(record.exc_info[1])
        return json.dumps(line, default=str)


def place(error: BaseException) -> str:
    """Where it happened. The message itself could hold text from a user."""
    frames = traceback.extract_tb(error.__traceback__)
    ours = [f for f in frames if "codetrace" in f.filename] or frames
    return f"{type(error).__name__} in {Path(ours[-1].filename).name}, line {ours[-1].lineno}" if ours else type(error).__name__


def start() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(Lines())
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
    logging.getLogger("uvicorn.access").disabled = True  # it would log full addresses
    logging.getLogger("alembic").setLevel(logging.WARNING)
