"""Ask questions in the terminal and check the replies against the computed answers."""

from __future__ import annotations

import random
import re
from collections import defaultdict
from collections.abc import Callable

from .questions import Question

LETTERS = "ABCDEFGHIJ"
# Code from a stranger could hold commands for the terminal, or marks that show a line in another order than it runs.
HIDDEN = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069\u200b\u2060\ufeff\U000e0000-\U000e007f]")


def plain(text: str) -> str:
    """Text from a project, made safe to print."""
    return HIDDEN.sub("", text)


def pick(questions: list[Question], count: int, seed: int | None = None) -> list[Question]:
    """A mix: one question of each kind in turn, easier ones first, covering different code where possible."""
    order = random.Random(seed)
    kinds: dict[str, list[Question]] = defaultdict(list)
    for question in questions:
        kinds[question.kind].append(question)
    for waiting in kinds.values():
        order.shuffle(waiting)
    turns = list(kinds.values())
    order.shuffle(turns)  # otherwise a short quiz would always hold the same kinds
    chosen: list[Question] = []
    covered: set[str] = set()
    while len(chosen) < count and any(turns):
        for waiting in turns:
            if waiting and len(chosen) < count:
                question = next((q for q in waiting if not covered & set(q.about)), waiting[0])
                waiting.remove(question)
                covered |= set(question.about)
                chosen.append(question)
    return sorted(chosen, key=lambda q: q.level)


def read_reply(question: Question, reply: str) -> list[int] | None:
    """Turn `b` or `A, C` into positions. None if it isn't a usable answer."""
    letters = re.sub(r"[\s,.>-]+", "", reply.upper())
    positions = [LETTERS.find(c) for c in letters]
    if not positions or any(not 0 <= p < len(question.options) for p in positions) or len(set(positions)) != len(positions):
        return None
    if question.type == "single" and len(positions) != 1:
        return None
    if question.type == "order" and len(positions) != len(question.options):
        return None
    return positions


def is_right(question: Question, positions: list[int]) -> bool:
    return positions == question.answer if question.type == "order" else sorted(positions) == sorted(question.answer)


def show(question: Question) -> str:
    lines = [question.prompt]
    if question.code:
        lines += ["", *("    " + line for line in question.code.split("\n")), ""]
    lines += [f"  {LETTERS[i]}. {option}" for i, option in enumerate(question.options)]
    return plain("\n".join(lines))


def explain(question: Question) -> str:
    letters = ("".join if question.type == "order" else ", ".join)(LETTERS[i] for i in question.answer)
    seen = "\n".join(f"    {e.path}:{e.line}  {e.text}" for e in question.evidence)
    return plain(f"  Answer: {letters}. {question.explanation}\n  See:\n{seen}")


HINTS = {"single": "one letter", "multi": "every letter that applies, such as AC", "order": "all letters in order, such as BCAD"}


def run(questions: list[Question], ask: Callable[[str], str] = input, say: Callable[[str], None] = print) -> tuple[int, int]:
    """Ask each question in turn. Returns (right, answered)."""
    score: dict[str, list[bool]] = defaultdict(list)
    for number, question in enumerate(questions, 1):
        say(f"\n--- {number} of {len(questions)} ({question.skill}) ---\n{show(question)}")
        while True:
            try:
                reply = ask(f"  Your answer ({HINTS[question.type]}, S to skip, Q to stop): ").strip()
            except (EOFError, KeyboardInterrupt):
                reply = "q"
            positions = read_reply(question, reply)
            if positions is not None or reply.lower() in ("s", "q"):
                break
            say("  Please type " + HINTS[question.type] + ".")
        if reply.lower() == "q":
            break
        if positions is not None:
            score[question.skill].append(is_right(question, positions))
            say("  Right." if score[question.skill][-1] else "  Not right.")
        say(explain(question))
    right, answered = sum(map(sum, score.values())), sum(map(len, score.values()))
    if answered:
        say(f"\nScore: {right} of {answered}")
        for skill, results in sorted(score.items(), key=lambda s: sum(s[1]) / len(s[1])):
            say(f"  {skill:<13} {sum(results)} of {len(results)}")
    return right, answered
