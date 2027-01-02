"""The teacher inside a lesson.

The first answer to a button was written in advance, so it is there at once and can't be wrong about the project. Everything else is asked of an
AI, which gets the lesson, the proven facts and the code of this lesson. What it says is never shown as a fact: the names in it are compared with
the project, and a paragraph with an unknown one says so. Without an AI, the course itself is searched.
"""

from __future__ import annotations

import itertools
import math
import re
from collections import Counter

from ..explain import MARKED
from ..gateway import Gateway
from .build import Course
from .facts import Facts
from .texts import TEXTS, folder, sections

# (id, what the button says)
BUTTONS = (
    ("simpler", "Can you explain this in even simpler words?"),
    ("again", "I didn't understand this part."),
    ("another", "Can you give me another example?"),
    ("why", "Why are we using this in our project?"),
    ("inside", "How does this actually work behind the scenes?"),
    ("steps", "Can you explain this step by step?"),
    ("before", "How is this connected to the previous topic?"),
)
OTHER_WORDS = {name: {part: [" ".join(p.split()) for p in text.split("\n\n") if p.strip()] for part, text in parts.items()} for name, _, parts in sections(folder("other-words.md"))}
MOST_MATERIAL = 11_000  # characters. The task and the rules need some room as well
MOST_TURNS = 4  # earlier questions that the AI gets to see
MOST_NAMES = 6_000
LONGEST = 900  # characters of one paragraph
ALIKE = 0.45  # share of the same word pairs, from which on two explanations are the same one
STOP = frozenset(["a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "do", "does", "for", "from", "get", "has", "have", "how", "i", "if", "in", "into", "is", "it", "its", "like", "me", "my", "not", "of", "on", "or", "our", "should", "so", "that", "the", "their", "them", "then", "there", "these", "they", "this", "to", "up", "us", "was", "we", "what", "when", "where", "which", "who", "why", "will", "with", "would", "you", "your", "mean", "means", "use", "used", "using", "explain", "tell", "here", "project", "work", "please", "understand", "difference", "between"])
TASK = """You are a patient private teacher. Your student built the project in the material, or works on it, but may know very little about programming.
The material holds the lesson they are reading, proven facts about their project, code from it, what was said before, and their question.
Answer the question in simple, warm, direct English, as if you sat next to them. Use short sentences. Explain each technical word in the moment you use it.
Begin with the answer itself. Then use an everyday picture, or go through it step by step, whatever helps more. Write 2 to 6 paragraphs of 1 to 4 sentences.
Never repeat an explanation or an example from the earlier replies or from the lesson. If the student is still confused, go a completely different way, and make it smaller.
For each paragraph say in `about` whether it is about "project" (this project and its code) or "general" (true everywhere).
About the project, say only what the facts and the code in the material show. If they don't show it, say that you can't see it there, and where the student could look.
Never invent files, functions, features, reasons or numbers. Write names from the code between backticks, exactly as they are.
In `check`, ask one short question with which the student can see whether they understood."""
FORM = {
    "type": "object",
    "properties": {
        "paragraphs": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"about": {"type": "string", "enum": ["project", "general"]}, "text": {"type": "string"}},
                "required": ["about", "text"],
                "additionalProperties": False,
            },
        },
        "check": {"type": "string"},
    },
    "required": ["paragraphs", "check"],
    "additionalProperties": False,
}


# --- what was written in advance ----------------------------------------


def prepared(course: Course, lesson: str, form: str) -> list[dict]:
    """Paragraphs as {"text", "basis"} for one of the buttons, or nothing if this lesson has no such text."""
    found, text = course.lessons[lesson], TEXTS.get(course.lessons[lesson].title) or TEXTS.get(lesson)
    parts = text.parts if text else OTHER_WORDS.get("feature" if lesson.startswith("feature-") else lesson, {})
    blocks = course.content(lesson)["blocks"]

    def of(*kinds: str) -> list[dict]:
        return [b for b in blocks if b["kind"] in kinds]

    def general(texts: list[str]) -> list[dict]:
        return [{"text": t, "basis": "general"} for t in texts]

    if form == "simpler" and parts.get("simpler"):
        return general(parts["simpler"])
    if form == "again" and parts.get("simpler"):
        remember = parts.get("remember", [])[:3]
        return general(["That's fine, it takes most people more than one try. Forget the details for a moment.", *parts["simpler"], *([f"If you only keep {len(remember)} things, keep these:", *(f"• {r}" for r in remember)] if remember else []),
                        "Which sentence of the lesson is the first one that you didn't understand? Copy it into the box, and I'll explain only this one."])
    if form == "another" and parts.get("another"):
        return general(parts["another"])
    if form == "why":
        mine = [f["text"] for b in of("facts") for f in b["facts"]]
        if mine:
            basis = next(b["basis"] for b in of("facts"))
            return [{"text": t, "basis": basis} for t in mine[:5]] + ([{"text": parts["why"][0], "basis": "general"}] if parts.get("why") else [])
    if form == "inside":
        return general([t for b in blocks if b.get("id") == "inside" for t in b["text"]]) or behind(course.facts, lesson)
    if form == "steps":
        if way := behind(course.facts, lesson):
            return [{"text": f"{n}. {p['text']}", "basis": "code"} for n, p in enumerate(way, 1)]
        steps = next((b for b in of("steps")), None)
        if steps:
            return [{"text": f"{n}. {step}", "basis": steps["basis"]} for n, step in enumerate(steps["steps"], 1)]
    if form == "before":
        order = [x.id for x in course.path()]
        before = [course.lessons[i] for i in map(course.id_of, found.needs) if i in course.lessons]
        if not before and lesson in order and order.index(lesson):
            before = [course.lessons[order[order.index(lesson) - 1]]]
        if before:
            first = before[0]
            return general([f"This builds on **{first.title}**: {first.gist}", f"Now it is about **{found.title}**: {found.gist}",
                            f"The first one is needed here: {'without it, the second one has nothing to work with.' if found.needs else 'it gave you the picture, and this lesson adds the next piece to it.'}"])
    return []


def behind(facts: Facts, lesson: str) -> list[dict]:
    """For lessons about the project: the way of one real request, in sentences that the code proves."""
    route = facts.busiest if lesson in ("your-tour", "your-example", "your-tools", "your-parts", "your-way") else None
    if lesson.startswith("feature-"):
        area = facts.areas[int(lesson.split("-")[1])]
        route = next((r for r in sorted(area.routes, key=lambda r: -len(facts.changes(r))) if facts.handler(r)), None)
    return [{"text": t, "basis": "code"} for t in facts.told(route)] if route else []


# --- without an AI ------------------------------------------------------


def words_of(text: str) -> set[str]:
    found = {w.lower() for w in re.findall(r"[A-Za-z][\w.+#-]*\w|\w", text)}
    return {w.removesuffix("s") if len(w) > 3 else w for w in found} - STOP


def search(course: Course, lesson: str, question: str) -> list[dict]:
    """What the course itself says about it: the best cards, at first those of this lesson, and where to read on."""
    wanted = words_of(question)
    cards = [(words_of(c["front"]), c) for x in course.lessons.values() for c in [*course.content(x.id)["cards"], {"lesson": x.id, "front": x.title, "back": x.gist}]]
    often = Counter(w for front, _ in cards for w in front)

    def weight(words: set[str]) -> float:
        """A rare word says more about the question than one that stands on every second card."""
        return sum(math.log(len(cards) / (often[w] or 0.5)) for w in words)

    whole = weight(wanted)
    ranked = [(weight(same) / whole + 0.3 * weight(same) / weight(front) + 0.1 * (c["lesson"] == lesson), c) for front, c in cards if (same := wanted & front)] if whole else []
    ranked.sort(key=lambda x: -x[0])
    good = [card for score, card in ranked if score >= 0.65][:3]
    if not good:
        return []
    homes = list(dict.fromkeys(c["lesson"] for c in good if c["lesson"] != lesson))
    return [{"text": f"**{c['front']}** {c['back']}", "basis": "general"} for c in good] + [{"text": f"Read on in the lesson “{course.lessons[i].title}”.", "basis": "general", "lesson": i} for i in homes[:2]]


def without_ai(course: Course, lesson: str, form: str, question: str, used: set[str], why: str) -> list[dict]:
    """The best that the course itself can do, and openly why it isn't more."""
    if form:
        for other in ("simpler", "another", "steps", "inside", "why"):
            if other not in used and other != form and (found := prepared(course, lesson, other)):
                return [{"text": "Let's look at it from another side.", "basis": "general"}, *found]
    elif found := search(course, lesson, question):
        return [{"text": "This is what the course says about it:", "basis": "general"}, *found, {"text": f"These are texts of the course, and not an answer to exactly your question. {why}", "basis": "note"}]
    return [{"text": f"I have no prepared answer to this. {why}", "basis": "note"},
            {"text": "What helps now: read the part “Behind the scenes” aloud, and stop at the first sentence that you can't explain. Then ask about a single word from it, such as “What does middleware mean?”. Those I can answer without an AI.", "basis": "general"}]


# --- with an AI ---------------------------------------------------------


def told(block: dict) -> list[str]:
    """One block of a lesson as plain text."""
    lines = [*block.get("text", [])] if isinstance(block.get("text"), list) else [block["text"]] if block.get("text") else []
    lines += [f"{n}. {s}" for n, s in enumerate(block.get("steps", []), 1)]
    lines += [" -> ".join(block["nodes"])] if block.get("nodes") else []
    lines += [f"{word}: {meaning}" for word, meaning in block.get("words", [])]
    lines += [f["text"] for f in block.get("facts", [])]
    lines += [f"- {i}" for i in block.get("items", [])]
    lines += [f"{q['text']} ({q['path']})" for q in block.get("quotes", [])]
    lines += [" | ".join(row) for row in [block.get("head", []), *block.get("rows", [])] if row]
    if block["kind"] == "lines":
        lines += [f"File {block['path']}", *(f"{x['line']}  {x['code']}" for x in block["lines"])]
    elif block.get("code"):
        lines += [f"File {block['path']}"] if block.get("path") else []
        lines += [block["code"]]
    return lines


def material(course: Course, lesson: str, question: str, turns: list[dict]) -> str:
    """Everything that the AI needs to know, the most important first, because the end is cut off when it gets too long.
    `turns` are the earlier {"question", "reply"} of this lesson, oldest first."""
    found, facts = course.lessons[lesson], course.facts
    asked = [f"The question of the student: {question}"]
    earlier = []
    for turn in turns[-MOST_TURNS:]:
        earlier += [f"Student: {turn['question']}", f"Your earlier reply, don't repeat it: {' '.join(p['text'] for p in turn['reply'])[:900]}"]
    about = [f"The project: {facts.name}", *([f"What its author says about it: {facts.about['text']}"] if facts.about else []),
             f"Technologies: {', '.join(t['name'] + ' for ' + t['purpose'] for t in facts.technologies) or 'none were recognised'}",
             *([f"Data: {', '.join(facts.things)}"] if facts.things else []), *([f"Requests: {', '.join(facts.title(r) for r in facts.routes[:20])}"] if facts.routes else [])]
    blocks = course.content(lesson)["blocks"]
    first = [b for b in blocks if b["basis"] in ("code", "words")]
    text = [line for b in (*first, *(b for b in blocks if b not in first)) if b["kind"] not in ("links", "ask") for line in ([f"[{b['title']}]"] if b["title"] else []) + told(b)]
    parts = [*asked, "", "What was said before:" if earlier else "", *earlier, "", "Proven facts about the project:", *about, "", f"The lesson “{found.title}”: {found.gist}", *text]
    return "\n".join(parts)[: MOST_MATERIAL - len(question) - 60] + f"\n\nOnce more, the question of the student: {question}"


def names_of(course: Course, symbols: list[str], paths: list[str]) -> list[str]:
    """Everything in the project that has a name. A reply of the AI may use no others."""
    facts = course.facts
    found = [*(t["name"] for t in facts.technologies), *facts.things, *(s["name"] for s in facts.settings), *(facts.title(r) for r in facts.routes), *(r["pattern"] for r in facts.routes),
             *(s["address"] for s in facts.screens), *paths, *(p.rsplit("/", 1)[-1] for p in paths), *symbols]
    return list(dict.fromkeys(found))[:MOST_NAMES]


def pairs(text: str) -> set[tuple[str, str]]:
    found = re.findall(r"\w+", text.lower())
    return set(itertools.pairwise(found))


def repeats(new: str, earlier: list[str]) -> bool:
    mine = pairs(new)
    return any(len(mine & pairs(old)) > ALIKE * max(1, min(len(mine), len(pairs(old)))) for old in earlier)


def unknown(text: str, known: str, names: set[str]) -> list[str]:
    """Names between backticks that are neither in the material nor in the project."""
    found = []
    for marked in (m.group(1) for m in MARKED.finditer(text) if m.group(1)):
        name = marked.strip().removesuffix("()")
        if name and name not in names and name.rsplit(".", 1)[-1] not in names and name not in known:
            found.append(name)
    return found


def reply(gateway: Gateway, text: str, names: list[str], earlier: list[str]) -> tuple[list[dict], str]:
    """The paragraphs, and who wrote them. An AI that only repeats itself is asked once more."""
    got = gateway.ask(TASK, text, FORM)
    said = " ".join(p["text"] for p in got.data["paragraphs"])
    if repeats(said, earlier):
        again = gateway.ask(TASK, f"{text}\n\nYour last try repeated an earlier reply. Use another picture and other words this time.", FORM)
        got = got if repeats(" ".join(p["text"] for p in again.data["paragraphs"]), earlier) else again
    known, listed, found = text, set(names), []
    for paragraph in got.data["paragraphs"][:8]:
        line = " ".join(paragraph["text"].split())[:LONGEST]
        # A general example may use names that the project doesn't have. A sentence about the project may not.
        strange = [n for n in unknown(line, known, listed) if paragraph["about"] == "project" or re.search(r"/|\.(?:jsx?|tsx?|py|java|json|css|html)$", n)]
        if line:
            found.append({"text": line, "basis": "unsure" if strange else "ai"} | ({"names": strange[:5]} if strange else {}))
    if found and got.data["check"].strip():
        found.append({"text": " ".join(got.data["check"].split())[:LONGEST], "basis": "check"})
    return found, got.service
