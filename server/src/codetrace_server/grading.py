"""From an answer to marks: with an AI, or by the users themselves."""

from __future__ import annotations

from dataclasses import asdict, replace
from datetime import UTC, datetime

from codetrace import explain as explaining
from codetrace import improve as improving
from codetrace.gateway import Gateway
from codetrace.grade import CONTRADICTED, MISSING, STATED, UNCLEAR, Mark, expected, follow_up, next_point
from codetrace.grade import grade as compare
from codetrace.open_questions import OpenQuestion
from codetrace.questions import Question as QuizQuestion
from codetrace.quiz import is_right

from .db import Answer

VERDICTS = (STATED, CONTRADICTED, MISSING, UNCLEAR)
SKILLS = {"request": "api", "page": "architecture", "change": "change", "choice": "decisions", "technology": "technology", "design": "design", "pitch": "introduction",
          "idea": "ideas"}
FOLLOW_UPS = 2
ENOUGH = 0.7  # of the facts, for an answer that would hold in an interview


def quiz(body: dict, choice: list[int]) -> dict:
    question = QuizQuestion.from_dict(body)
    right = is_right(question, choice)
    return {"state": "done", "given": {"choice": choice}, "right": right, "score": float(right), "marked_by": "code", "answered": datetime.now(UTC)}


def with_ai(gateway: Gateway, body: dict, answer: Answer) -> dict:
    """Marks for the first answer, or for the reply to the last follow-up question."""
    question = OpenQuestion.from_dict(body)
    facts = expected(question)
    asked = answer.follow_ups or []
    if asked and asked[-1].get("reply") is not None:
        marks = read(answer.marks, facts)
        number = asked[-1]["fact"]
        again = compare(gateway, question, asked[-1]["reply"], [facts[number]], asked[-1]["text"])[0]
        if again.verdict != MISSING:  # an empty reply doesn't make the first one worse
            again.hinted, again.disputed = again.verdict == STATED, marks[number].disputed
            marks[number] = again
        served = answer.marked_by
    else:
        marks = compare(gateway, question, answer.given["text"])
        served = next((m.service for m in marks if m.service), "code")
    return {**result(marks, asked), "marked_by": served, "answered": datetime.now(UTC)}


def by_hand(body: dict, verdicts: list[str]) -> dict:
    marks = [Mark(fact, verdict) for fact, verdict in zip(expected(OpenQuestion.from_dict(body)), verdicts, strict=True)]
    return {**score(marks), "marks": [plain(m) for m in marks], "state": "done", "marked_by": "self", "answered": datetime.now(UTC)}


def result(marks: list[Mark], asked: list[dict]) -> dict:
    """With another follow-up question, if one could still help."""
    found = {**score(marks), "marks": [plain(m) for m in marks], "follow_ups": asked, "state": "done", "error": ""}
    done = [marks[f["fact"]].fact for f in asked]
    if len(asked) < FOLLOW_UPS and (mark := next_point(marks, done)):
        number = next(n for n, m in enumerate(marks) if m is mark)
        found |= {"follow_ups": [*asked, {"fact": number, "text": follow_up(mark, marks, done), "reply": None}], "state": "follow-up"}
    return found


def score(marks: list[Mark]) -> dict:
    """What the user disagrees with doesn't count, for or against them."""
    counted = [m for m in marks if not m.disputed]
    if not counted:
        return {"score": None, "right": None}
    share = sum(m.verdict == STATED for m in counted) / len(counted)
    return {"score": share, "right": share >= ENOUGH and not any(m.verdict == CONTRADICTED for m in counted)}


def plain(mark: Mark) -> dict:
    return {"verdict": mark.verdict, "quote": mark.quote, "problem": mark.problem, "hinted": mark.hinted, "disputed": mark.disputed}


def read(marks: list[dict], facts: list) -> list[Mark]:
    return [Mark(fact, **mark) for fact, mark in zip(facts, marks, strict=True)]


def facts_of(body: dict) -> list[dict]:
    """What the user gets to see after answering."""
    return [{"text": f.text, "evidence": [asdict(e) for e in f.evidence]} for f in expected(OpenQuestion.from_dict(body))]


def better(gateway: Gateway, body: dict, answer: Answer) -> dict:
    """The facts as the student was asked for them, and everything they said, with the follow-up questions."""
    question = spoken(body)
    said = [answer.given["text"], *(f"Asked: {f['text']} They said: {f['reply']}" for f in answer.follow_ups or [] if f.get("reply"))]
    remarks = {MISSING: " (Left out.)", CONTRADICTED: " (Said wrongly.)"}
    marks = {fact.text: remarks[mark["verdict"]] for fact, mark in zip(question.facts, answer.marks or [], strict=False) if mark["verdict"] in remarks}
    return improving.improve(gateway, question, said, marks) | {"good": already(question, answer)}


def better_from_facts(body: dict, answer: Answer) -> dict:
    question = spoken(body)
    return improving.from_facts(question) | {"good": already(question, answer)}


def already(question: OpenQuestion, answer: Answer) -> str:
    """What was good comes from the marks and not from the AI, because an AI also praises what nobody said."""
    return " ".join(fact.text for fact, mark in zip(question.facts, answer.marks or [], strict=False) if mark["verdict"] == STATED and not mark["disputed"])


def spoken(body: dict) -> OpenQuestion:
    question = OpenQuestion.from_dict(body)
    return replace(question, facts=expected(question))


def explanation(gateway: Gateway, body: dict) -> dict:
    found = explaining.explain(gateway, OpenQuestion.from_dict(body))
    return {
        "sentences": [{"text": s.text, "lines": [{"path": c.path, "line": c.line, "text": c.text} for c in s.lines]} for s in found.sentences],
        "dropped": len(found.dropped),
        "service": found.service,
    }
