"""What the user can defend, what is weak, what is due, and what to do on each day until the interview."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta

PAUSES = (1, 3, 7, 14, 30)  # days until a question comes back, longer after each right answer
MINUTES = {"quiz": 1.5, "open": 5}
INTERVIEW = 25  # minutes
MAX_DAYS = 60


@dataclass
class State:
    """Where the user stands with one question."""

    name: str = "new"  # new, weak, defended
    due: datetime | None = None
    streak: int = 0


def states(history: list[tuple[str, bool, datetime]]) -> dict[str, State]:
    """From all answers as (question, right, time), oldest first."""
    found: dict[str, State] = defaultdict(State)
    for question, right, when in history:
        state = found[question]
        # Answering the same question five times in a row is one repetition, not five.
        if right and (state.streak == 0 or state.due is None or when >= state.due - timedelta(hours=12)):
            state.streak += 1
        elif not right:
            state.streak = 0
        state.name = "defended" if right else "weak"
        state.due = when + timedelta(days=PAUSES[min(max(state.streak, 1), len(PAUSES)) - 1])
    return dict(found)


def wanted(state: State | None, now: datetime) -> int:
    """How much a question deserves to be asked now: 0 first."""
    if state is None or state.name == "new":
        return 1
    return 0 if state.name == "weak" or state.due <= now else 2


def coverage(groups: dict[str, list[str]], known: dict[str, State], now: datetime) -> list[dict]:
    """For each group of questions, such as a skill or a file, how many are defended, weak and new."""
    found = []
    for name, questions in groups.items():
        counts = {"defended": 0, "weak": 0, "new": 0, "due": 0}
        for question in questions:
            state = known.get(question)
            counts[state.name if state else "new"] += 1
            counts["due"] += bool(state and state.due <= now)
        found.append({"name": name, "total": len(questions), **counts})
    return sorted(found, key=lambda g: (-g["weak"], -g["total"], g["name"]))


def plan(today: date, interview: date, minutes: int, left: dict[str, int], again: int) -> list[dict]:
    """The days from today to the day before the interview.

    `left` holds the new questions as {"quiz": n, "open": n}, `again` the weak and due ones.
    """
    days = min((interview - today).days, MAX_DAYS)
    if days <= 0:
        return [{"day": today.isoformat(), "focus": "today", "tasks": [task("introduction"), task("weak", 5)]}]
    rehearsal = max(1, round(days * 0.25)) if days > 1 else 0
    left, found = dict(left), []
    for number in range(days):
        day, room, tasks = today + timedelta(days=number), float(minutes), []
        if number >= days - rehearsal:
            focus = "rehearse"
            tasks.append(task("introduction"))
            for _ in range(max(1, int(room * 0.7 // INTERVIEW))):
                tasks.append(task("interview"))
            tasks.append(task("weak", max(3, int(room * 0.2 // MINUTES["quiz"]))))
        else:
            focus = "learn" if number < (days - rehearsal) * 0.6 else "deepen"
            if number == 0:
                tasks.append(task("read"))
                room *= 0.7
            if again or number > 0:
                size = max(3, int(room * (0.2 if focus == "learn" else 0.4) // MINUTES["quiz"]))
                tasks.append(task("weak", min(size, again) if number == 0 else size))
                room -= size * MINUTES["quiz"]
            written = min(left.get("open", 0), max(1, int(room * 0.5 // MINUTES["open"])))
            if written:
                tasks.append(task("open", written))
                left["open"] -= written
                room -= written * MINUTES["open"]
            quick = min(left.get("quiz", 0), max(3, int(room // MINUTES["quiz"])))
            if quick:
                tasks.append(task("quiz", quick))
                left["quiz"] -= quick
        found.append({"day": day.isoformat(), "focus": focus, "tasks": tasks})
    return found


def task(kind: str, count: int = 1) -> dict:
    return {"kind": kind, "count": count}
