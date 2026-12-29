"""Verdicts that the user disagrees with. They are saved on this computer, because each one can become a test."""

from __future__ import annotations

import json
import time
import uuid
from pathlib import Path

from .grade import Mark
from .redact import redact

FOLDER = Path.home() / ".codetrace" / "disputes"


def save(mark: Mark, asked: str, wrong: str, folder: Path = FOLDER) -> bool:
    """`wrong` is "fact" (the analyzer made a mistake) or "verdict" (the AI misread the answer). False if it can't be saved."""
    case = {
        "date": time.strftime("%Y-%m-%d"), "wrong": wrong, "question": asked, "fact": mark.fact.text,
        "proof": [f"{e.path}:{e.line}  {e.text}" for e in mark.fact.evidence],
        "answer": mark.answer, "quote": mark.quote, "verdict": mark.verdict, "problem": mark.problem, "service": mark.service,
    }
    clean = {name: [redact(v)[0] for v in value] if isinstance(value, list) else redact(value)[0] for name, value in case.items()}
    try:
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        (folder / f"{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}.json").write_text(json.dumps(clean, indent=1, ensure_ascii=False), "utf-8")
    except OSError:
        return False
    return True


def load(folder: Path = FOLDER) -> list[dict]:
    cases = []
    for file in sorted(folder.glob("*.json")):
        try:
            cases.append(json.loads(file.read_text("utf-8")))
        except (OSError, ValueError):
            continue  # damaged
    return [case for case in cases if isinstance(case, dict)]


def forget(folder: Path = FOLDER) -> int:
    files = list(folder.glob("*.json"))
    for file in files:
        file.unlink(missing_ok=True)
    return len(files)
