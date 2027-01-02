"""How an answer could be said in an interview: in the words of the student where they were right, and with nothing that the code doesn't show."""

from __future__ import annotations

import itertools
import re

from .course.facts import MOVABLE, in_order
from .course.tutor import unknown
from .gateway import Gateway
from .open_questions import Fact, OpenQuestion

TASK = """The material holds an interview question about a student's own project, proven facts, and what the student said.
Write how the student could answer this question out loud in a real interview: 60 to 140 words, first person, simple spoken English, whole sentences, no lists.
Keep the student's own words and thoughts wherever they are right. Add what is missing from the facts, and correct what is wrong without mentioning that it was wrong.
Tell the facts in the order in which they are listed, each one only once, also if the student told them in another order. Where a fact says that its moment isn't known, join it without "then", "first" or "after". Don't sum the steps up again at the end.
Use only the facts. Never invent reasons, numbers, features or names. If a reason is missing that only the student can know, leave it out.
Write names from the code between backticks, exactly as they are.
In `tip`, take the most important fact that is marked as left out or said wrongly, and tell the student in one sentence why an interviewer cares about it. If none is marked, name what they could explain next. Speak to them as "you". Give no advice about the voice or about pauses."""
FORM = {
    "type": "object",
    "properties": {"answer": {"type": "string"}, "tip": {"type": "string"}},
    "required": ["answer", "tip"],
    "additionalProperties": False,
}
LONGEST = 1_600  # characters
ORDER = re.compile(r"\b(?:then|after|afterwards|next|finally|later|once)\b", re.IGNORECASE)
RECAP = re.compile(r"(?<=[.!?]) (?:So|Overall|Essentially|In (?:short|summary|total|the end)|To sum up|All in all)\b(?:(?![.!?] [A-Z`]).)*$")


def place(fact: Fact) -> tuple[str, int] | None:
    return (fact.evidence[0].path, fact.evidence[0].line) if fact.kind in MOVABLE and fact.evidence else None


def material(question: OpenQuestion, said: list[str], marks: dict[str, str]) -> str:
    facts, known, lines = in_order(question.facts, place), "", []
    for number, fact in enumerate(facts, 1):
        at = place(fact)
        known = known or (at[0] if at else "")
        lines.append(f"{number}. {fact.text}" + (" (Its moment isn't known.)" if at and at[0] != known else "") + marks.get(fact.text, ""))  # lines of two files can't be compared
    return "\n".join(["The question: " + question.prompt, "Proven facts:", *lines, "What the student said:", *said])[:10_000]


def turned(answer: str, question: OpenQuestion) -> str:
    """Two steps that the answer tells the other way round than the code does, as a sentence for the AI. Empty if there are none."""
    steps = sorted((f for f in question.facts if place(f)), key=place)
    for one, two in itertools.pairwise(steps):
        names, others = (set(re.findall(r"`([^`]+)`", f.text)) for f in (one, two))
        first, second = (min((answer.find(f"`{n}`") for n in own if f"`{n}`" in answer), default=-1) for own in (names - others, others - names))
        if place(one)[0] == place(two)[0] and 0 <= second < first and ORDER.search(answer[second:first]):
            return f"In the code, this comes first: {one.text} This comes after it: {two.text}"
    return ""


def improve(gateway: Gateway, question: OpenQuestion, said: list[str], marks: dict[str, str] | None = None) -> dict:
    """With a name that is neither in the facts nor in the student's answer, or with steps in the wrong order, the whole text is thrown away.
    Nobody should learn it by heart. `marks` gives a remark for some facts, such as " (Left out.)"."""
    text = material(question, said, marks or {})
    reply = gateway.ask(TASK, text, FORM)
    if wrong := turned(reply.data["answer"], question):
        reply = gateway.ask(TASK, f"{text}\n\nYour last try told two steps the wrong way round. {wrong}", FORM)
    answer = without_recap(" ".join(reply.data["answer"].split()))
    if not answer or len(answer) > LONGEST or unknown(answer, text, set()) or turned(answer, question):
        return from_facts(question)
    return {"answer": answer, "tip": " ".join(reply.data["tip"].split())[:400], "service": reply.service}


def without_recap(answer: str) -> str:
    """The last sentence often says everything once more, and mixes up the order while doing it. It is cut if enough is left."""
    shorter = RECAP.sub("", answer)
    return shorter if len(shorter.split()) >= 40 else answer


def from_facts(question: OpenQuestion) -> dict:
    """Without an AI: the facts in their order. That isn't elegant, but each word of it is true."""
    facts = [fact.text if fact.text.endswith((".", "!", "?")) else fact.text + "." for fact in in_order(question.facts, place)]
    return {"answer": " ".join(facts), "tip": "These are the proven facts in their order. Say them in your own words, and begin with the one that matters most to the person who uses it.", "service": ""}
