"""The evening before the interview: the whole project on one page, and what to say in one, three and five minutes."""

from __future__ import annotations

from .prepare import SPOKEN, Preparation
from .texts import IDEAS, TEXTS, TOOLS

# Lines as in `prepare.md`. A line whose facts are missing is left out, and what only the author knows is a gap.
ONE = """{introduction}
{problem}
{users}
People can {features}.
Technically, it is built with {technologies}.
What I know best is {main_feature}."""
THREE = """{introduction}
{problem}
{users}
People can {features}.
{stack_story}
Let me follow one action through the project. {way}
{limit_sentence}
{next}"""
FIVE = """{introduction}
{problem}
{users}
People can {features}.
{stack_story}
{rules_place}
Let me follow one action through the project. {way}
{second}
{refusal}
{choice}
{things}
{guards}
{login}
{hardest}
{limit_sentence}
{tight_better}
{next}
{learned}"""
LIKELY = ("tell-me", "click", "hardest", "my-part", "architecture", "together", "data-model", "login", "limits", "failure", "allowed", "hundred", "next", "again")
MOST_IDEAS = 14


def revision(preparation: Preparation) -> dict:
    course, facts = preparation.course, preparation.facts
    questions = preparation.questions
    why = [q for name, q in questions.items() if name.startswith("why-")][:2]
    likely = [*(questions[name] for name in LIKELY[:6] if name in questions), *why, *(questions[name] for name in LIKELY[6:] if name in questions)][:12]
    return {
        "overview": preparation.answer("{introduction}\n{problem}\n{users}\nPeople can {features}.\n{kept}"),
        "talks": [{"minutes": minutes, **timed(preparation.answer(lines))} for minutes, lines in ((1, ONE), (3, THREE), (5, FIVE))],
        "technologies": [
            {"name": t["name"], "purpose": t["purpose"], "what": t["what"], "reason": facts.decided(t["name"])["reason"], "cost": TOOLS[t["name"]]["cost"] if t["name"] in TOOLS else "",
             "lesson": course.id_of(t["name"]) if course.id_of(t["name"]) in course.lessons else ""} for t in facts.technologies],
        "flow": flow(preparation),
        "decisions": [{"topic": topic, **facts.decided(topic)} for topic in sorted(facts.material.decisions) if facts.decided(topic)["reason"]],
        "likely": [{"id": q["id"], "prompt": q["prompt"], "level": q["level"], "answer": q["answer"], "seconds": q["seconds"]} for q in likely],
        "limits": preparation.answer("{limit}\n{tight_better}\n{next}\n{next_idea}"),
        "ideas": [{"id": name, "title": IDEAS[name]["title"], "remember": TEXTS[name].parts["remember"][:3]} for name in IDEAS if name in course.lessons and course.lessons[name].core][:MOST_IDEAS],
    }


def timed(answer: list[dict]) -> dict:
    """How long it takes to say, without the gaps, so that nobody believes in a minute that is none."""
    words = sum(len(a["text"].split()) for a in answer if a["basis"] != "you")
    return {"answer": answer, "seconds": round(words / SPOKEN * 60 / 5) * 5, "gaps": sum(a["basis"] == "you" for a in answer)}


def flow(preparation: Preparation) -> list[dict]:
    """The way of one action, one sentence for each station."""
    facts = preparation.facts
    return [{"text": sentence, "evidence": [{"path": facts.busiest["path"], "line": facts.busiest["line"], "text": ""}] if n == 0 else []} for n, sentence in enumerate(facts.told(facts.busiest))] if facts.busiest else []
