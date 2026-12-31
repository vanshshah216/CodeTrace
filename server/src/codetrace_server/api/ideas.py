"""The lessons. They are the same for everybody. What a project has to do with them is in its overview."""

from __future__ import annotations

from codetrace.learn import LESSONS
from fastapi import APIRouter

from .common import Me

router = APIRouter()
GROUPS = [{"id": number, "title": title, "text": text} for number, title, text in LESSONS["groups"]]
IDEAS = [
    {**lesson, "docs": dict(zip(("title", "url"), lesson["docs"], strict=True)),
     "ask": [{"prompt": prompt, "points": [point for point, _ in points]} for prompt, *points in lesson["ask"]]}
    for lesson in LESSONS["ideas"]
]


@router.get("/ideas")
def ideas(_: Me) -> dict:
    return {"groups": GROUPS, "ideas": IDEAS}
