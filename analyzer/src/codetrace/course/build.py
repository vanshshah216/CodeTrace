"""Puts the course for one project together: which chapters it needs, what stands in each lesson, its cards and its questions."""

from __future__ import annotations

import hashlib
import random
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

from . import project as own
from .facts import Facts, Material, block
from .texts import FILES, IDEAS, TEXTS, TOOLS, Check, Text, folder, read

# (id, title, what it is about)
CHAPTERS = (
    ("project", "Getting to know your project", "What it is, who it is for and what people can do with it."),
    ("basics", "The fundamentals", "The words and ideas that everything else is built on. No knowledge is needed."),
    ("technologies", "The technologies you used", "What each one is, which problem it solves, and what it does in your project."),
    ("architecture", "The architecture", "The big parts, how they talk to each other, and the way of one action through all of them."),
    ("features", "How each feature works", "What happens behind the scenes, step by step, with your own code."),
    ("data", "The data", "What is stored, how it belongs together, and how it is found again."),
    ("screen", "How the screen works", "How a page is drawn, remembers things and reacts to people."),
    ("server", "How the server works", "How requests are received, checked and answered."),
    ("code", "Inside your code", "The files you should know, your decisions, and the ideas that nearly every file uses."),
    ("safety", "Keeping it safe", "Who may do what, and how strangers are kept out."),
    ("trouble", "Errors and challenges", "What can go wrong, what your project does about it, and how to talk about a hard problem."),
    ("future", "Limits and next steps", "What your project can't do yet, what happens with many more people, and what you would do next."),
)
HOME = {"code": "code", "screen": "screen", "server": "server", "data": "data", "safety": "safety", "design": "future", "work": "trouble"}  # of each group of ideas
MOVED = {"parts": "architecture", "layers": "architecture", "services": "architecture", "routing": "screen", "errors": "trouble", "failures": "trouble", "watching": "trouble"}
# Without these, nobody can explain a project that uses them. The others are worth knowing too, but can wait.
CORE = {"modules", "async", "lists", "missing", "errors", "types", "components", "state", "effects", "routing", "forms", "shared-state", "http", "rest", "middleware", "validation", "settings", "realtime", "models", "relations", "orm", "indexes", "transactions", "passwords", "login", "permissions", "row-rules", "injections", "parts", "layers", "scaling", "cache", "queues", "tests"}
FORMS = ("project", "basics", "tech", "idea")
WORDS_A_MINUTE = 170
# Questions that the analyzer computed from the code can join the test of these chapters. The second part is the lesson to read again.
QUIZ_SKILLS = {"features": ("api", "your-way"), "data": ("data", "your-data"), "safety": ("security", "permissions"), "architecture": ("architecture", "your-parts"),
               "code": ("change", "your-files"), "trouble": ("debugging", "your-failures")}
TESTS: dict[str, list[Check]] = {text.name: text.checks for text in read(folder("tests.md"), "tests")}
FEW_CARDS = 6
MOST_ASKED = 10  # in one chapter test


@dataclass
class Lesson:
    id: str
    title: str
    gist: str
    chapter: str
    form: str
    core: bool = True
    state: str = ""  # found: in this project. next: not found, but with a reason to know it
    needs: list[str] = field(default_factory=list)
    minutes: int = 5
    source: Callable[[], dict] | None = None  # {"blocks", "cards", "checks"} of a lesson about the project


def slug(name: str) -> str:
    return "-".join("".join(c.lower() if c.isalnum() else " " for c in name).split())


def key(kind: str, lesson: str, text: str) -> str:
    """The same question keeps its key when lessons are moved or added."""
    return f"{kind}:{lesson}:{hashlib.sha256(text.encode()).hexdigest()[:10]}"


class Course:
    def __init__(self, material: Material):
        self.facts = Facts(material)
        self.lessons: dict[str, Lesson] = {}
        for lesson in self.all():
            self.lessons[lesson.id] = lesson
        self.order = [lesson for chapter, *_ in CHAPTERS for lesson in self.lessons.values() if lesson.chapter == chapter]
        self._content: dict[str, dict] = {}

    # --- which lessons there are ----------------------------------------

    def all(self) -> Iterable[Lesson]:
        facts, pages = self.facts, own.Pages(self.facts)
        for lesson in pages.lessons():
            yield Lesson(**lesson)
        for text in TEXTS.values():
            if text.form == "basics" and (text.name in ("program", "reading", "packages") or (facts.data if text.name == "database" else facts.web)):
                yield Lesson(text.name, text.settings["title"], text.settings["gist"], "basics", "basics", True, "", text.needs, int(text.settings["minutes"]))
        for tool in facts.technologies:
            text = TEXTS.get(tool["name"])
            if text and text.form == "tech":
                yield Lesson(f"tool-{slug(text.name)}", text.name, tool["what"], "technologies", "tech", True, "found", text.needs, 5)
        for name, idea in IDEAS.items():
            state = facts.learned.get(name, {}).get("state", "")
            chapter = MOVED.get(name) or HOME[idea["group"]]
            if name in ("models", "relations", "indexes") and facts.data and not state:
                state = "next"  # the data is there, but the map didn't recognise it
            length = sum(len(p.split()) for part in TEXTS[name].parts.values() for p in part) + sum(len(p.split()) for p in (*idea["text"], *idea["steps"], idea["cost"], idea["when"]))
            yield Lesson(name, idea["title"], idea["gist"], chapter if state else "library", "idea", state == "found" and name in CORE, state, TEXTS[name].needs,
                         max(4, round(length / WORDS_A_MINUTE) + 2))

    def outline(self) -> list[dict]:
        """The chapters that this project needs, and at the end the lessons that have nothing to do with it."""
        found = []
        for name, title, gist in (*CHAPTERS, ("library", "More to discover", "Ideas that your project doesn't use. Nobody expects them because of this project, but they are common in interviews.")):
            lessons = sorted((x for x in self.lessons.values() if x.chapter == name), key=lambda x: (not x.core, x.state == "next") if x.form == "idea" else (False, False))
            if lessons and (name in ("basics", "library") or any(x.form in ("project", "tech") or x.state for x in lessons)):
                found.append({"id": name, "title": title, "gist": gist, "test": name != "library" and len(self.pool(name)) >= 2,
                              "lessons": [{"id": x.id, "title": x.title, "gist": x.gist, "core": x.core, "state": x.state, "minutes": x.minutes} for x in lessons]})
        return found

    def path(self) -> list[Lesson]:
        """All lessons in the order in which they are read."""
        return [self.lessons[lesson["id"]] for chapter in self.outline() if chapter["id"] != "library" for lesson in chapter["lessons"]]

    # --- one lesson -----------------------------------------------------

    def content(self, name: str) -> dict:
        """{"blocks", "cards", "checks"}"""
        if name not in self._content:
            lesson = self.lessons[name]
            found = lesson.source() if lesson.source else self.taught(lesson)
            cards = dict(reversed(found["cards"]))  # the first of two with the same front stays
            cards = {front: cards[front] for front, _ in found["cards"]}
            for front, back in own.SPARE.get(name, []):
                if len(cards) < FEW_CARDS:
                    cards.setdefault(front, back)
            self._content[name] = {
                "blocks": [linked for b in found["blocks"] if b and (linked := self.linked(b))],
                "cards": [{"key": key("card", name, front), "lesson": name, "front": front, "back": back} for front, back in cards.items()],
                "checks": [asked(key("check", name, c.prompt), name, c) for c in found["checks"]],
            }
        return self._content[name]

    def connected(self, lesson: Lesson) -> dict | None:
        return block("links", "What this builds on", ids=lesson.needs) if lesson.needs else None

    def linked(self, found: dict) -> dict | None:
        """Lessons that this course doesn't have are left out, and so is a block without any."""
        if found["kind"] != "links":
            return found
        known = [self.lessons[self.id_of(n)] for n in found["ids"] if self.id_of(n) in self.lessons]
        return {**{k: v for k, v in found.items() if k != "ids"}, "links": [{"id": x.id, "title": x.title, "text": x.gist} for x in known]} if known else None

    def id_of(self, text: str) -> str:
        return f"tool-{slug(text)}" if text in TOOLS else text

    def taught(self, lesson: Lesson) -> dict:
        """A lesson with a text that somebody wrote, joined with what the project has to do with it."""
        if lesson.form == "tech":
            return self.tool(lesson)
        text = TEXTS[lesson.id]
        return self.idea(lesson, text, IDEAS[lesson.id]) if lesson.form == "idea" else self.basic(lesson, text)

    def basic(self, lesson: Lesson, text: Text) -> dict:
        part = text.parts.get
        blocks = [
            self.connected(lesson),
            block("text", "From the very beginning", text=part("start")),
            block("text", "Why does it exist?", text=part("why")),
            block("example", "An example from everyday life", text=part("example")),
            block("steps", "Step by step", steps=part("steps")),
            block("flow", nodes=part("flow")),
            block("words", "New words", words=list(text.words.items())),
            block("code", "How it looks", code=text.code),
            *own.basic_in_project(self.facts, lesson.id),
            block("text", "Behind the scenes", text=part("inside"), id="inside"),
            block("text", "What happens when it goes wrong?", text=part("fails")),
            block("list", "Mistakes that beginners make", items=part("mistakes"), tone="mistakes"),
            block("list", "Remember", items=part("remember"), tone="remember"),
        ]
        known = " ".join(q for q, _ in text.cards).lower()
        words = [(f"What does “{word}” mean?", meaning) for word, meaning in text.words.items() if word.lower() not in known]
        return {"blocks": blocks, "cards": [*text.cards, *words[:4]], "checks": text.checks}

    def idea(self, lesson: Lesson, text: Text, idea: dict) -> dict:
        part = text.parts.get
        blocks = [
            self.connected(lesson),
            block("text", "From the very beginning", text=part("start")),
            block("text", "Why does it exist?", text=part("why")),
            block("example", "An example from everyday life", text=[idea["text"][0], *part("example")]),
            block("text", "", text=idea["text"][1:]) if len(idea["text"]) > 1 else None,
            block("steps", "How to do it, step by step", steps=idea["steps"]),
            block("flow", nodes=idea["flow"]) if idea.get("flow") else None,
            block("words", "New words", words=list(idea["words"].items())),
            block("code", "A small example", code=idea["code"]) if idea.get("code") else None,
            *self.in_project(lesson),
            block("text", "Behind the scenes", text=part("inside"), id="inside"),
            block("text", "What happens when it goes wrong?", text=part("fails")),
            block("text", "When does it fit, and what does it cost?", text=[idea["when"], idea["cost"]]),
            block("list", "Common mistakes", items=idea["mistakes"], tone="mistakes"),
            block("list", "Remember", items=part("remember"), tone="remember"),
        ]
        cards = [*text.cards, *((f"What does “{word}” mean?", meaning) for word, meaning in list(idea["words"].items())[:4] if not any(word.lower() in q.lower() for q, _ in text.cards))]
        if self.facts.found(lesson.id):
            cards.append((f"“{idea['title'].split(':')[0]}”: where does your project use it?", " ".join(self.facts.learned[lesson.id]["text"])))
        return {"blocks": blocks, "cards": cards, "checks": text.checks}

    def in_project(self, lesson: Lesson) -> list[dict]:
        """What the map knows about an idea in this project, with one place explained line by line."""
        learned = self.facts.learned.get(lesson.id)
        if not learned:
            return [block("text", "In your project", "code", text=["CodeTrace didn't find this in your project. Nobody will ask you where you used it, but the idea itself is a common question."])]
        if learned["state"] == "next":
            return [block("facts", "Why this matters for your project", "better", facts=[{"text": t, "evidence": learned["evidence"] if n == 0 else []} for n, t in enumerate(learned["text"])],
                          after="It wasn't found in your code. If you did it somewhere else, for example in a dashboard, say where.")]
        found = [block("facts", "In your project", "code", facts=[{"text": t, "evidence": learned["evidence"] if n == 0 else []} for n, t in enumerate(learned["text"])])]
        for evidence in learned["evidence"]:
            lines = self.facts.around(evidence["path"], evidence["line"], lesson.id)
            if lines:
                return [*found, block("lines", "One of these places, line by line", "code", **lines)]
        return found

    def place_of(self, evidence: list[dict]) -> dict | None:
        """The place that shows most. A list of imports teaches nothing."""
        places = [lines for e in evidence if (lines := self.facts.around(e["path"], e["line"], ""))]
        best = max(places, key=lambda lines: sum(not x["text"].startswith("Gets ") for x in lines["lines"]), default=None)
        return block("lines", "One of these places, line by line", "code", **best) if best and sum(not x["text"].startswith("Gets ") for x in best["lines"]) > 1 else None

    def tool(self, lesson: Lesson) -> dict:
        facts, tool = self.facts, next(t for t in self.facts.technologies if t["name"] == lesson.title)
        text, name = TEXTS[lesson.title], lesson.title
        part, more = text.parts.get, TOOLS[name]
        decided = facts.decided(name)
        others = [t for t in facts.technologies if t["name"] != name]
        used = f"Your project uses {name} for {tool['purpose']}. It is used in {tool['files']} file{'' if tool['files'] == 1 else 's'}."
        blocks = [
            self.connected(lesson),
            block("text", f"What is {name}?", text=[more["what"], *part("start")]),
            block("example", "An example from everyday life", text=part("example")),
            block("text", "Which problem does it solve?", text=[more["why"]]),
            block("facts", "In your project", "code", facts=[{"text": used, "evidence": tool["evidence"]}]),
            self.place_of(tool["evidence"]),
            block("text", "How does it work inside?", text=part("inside"), id="inside"),
            block("text", "What happens when it goes wrong?", text=part("fails")) if part("fails") else None,
            block("table", "What else is there?", head=["", "What it means"],
                  rows=[["What it costs you", more["cost"]], ["What others use instead", more["instead"] + "."], ["When you stay with it", more["why"]]]),
            own.neighbours(facts, tool, others),
            block("ask", f"Why did you choose {name}?", "you", topic=name, saved=decided["reason"],
                  text=[("The code shows that you use it, but not why. An honest reason is a good reason: “I already knew it”, “the course used it” or “it was already part of the template” are all fine, "
                        "if you can also say what it costs you."), f"A reason that others give: {more['why']}"]),
            block("list", "Remember", items=part("remember"), tone="remember"),
        ]
        purposes = list(dict.fromkeys(t["purpose"] for t in others if t["purpose"] != tool["purpose"]))
        checks = list(text.checks)
        if len(purposes) > 1:
            checks.append(Check(f"What does your project use {name} for?", [f"For {tool['purpose']}", *(f"For {p}" for p in purposes[:3])],
                                [f"It is used in {tool['evidence'][0]['path']}.", *(f"Your project uses {', '.join(t['name'] for t in others if t['purpose'] == p)} for that." for p in purposes[:3])], 0))
        cards = [*text.cards, (f"What does your project use {name} for?", f"For {tool['purpose']}. For example in {tool['evidence'][0]['path']}."),
                 (f"What could be used instead of {name}?", more["instead"] + "."), (f"What is a drawback of {name}?", more["cost"])]
        return {"blocks": blocks, "cards": list({front: (front, back) for front, back in cards}.values()), "checks": checks}

    # --- the test at the end of a chapter --------------------------------

    def pool(self, chapter: str) -> list[dict]:
        """Everything that a chapter can ask: its lessons, and scenarios that join several of them."""
        there = {x.id for x in self.lessons.values() if x.chapter != "library"}
        found = [check for x in self.lessons.values() if x.chapter == chapter and (x.core or x.form != "idea") for check in self.content(x.id)["checks"]]
        return found + [asked(key("check", f"test-{chapter}", c.prompt), next(iter(c.needs), ""), c) for c in TESTS.get(chapter, []) if all(self.id_of(n) in there for n in c.needs)]

    def test(self, chapter: str, wrong: set[str] = frozenset(), seen: set[str] = frozenset(), quiz: Iterable[dict] = ()) -> list[dict]:
        """At most ten questions, the easy ones first: what was wrong before, scenarios, questions about the code, and one from each lesson."""
        pool = self.pool(chapter)
        joined = [c for c in pool if c["key"].startswith("check:test-")]
        taught = [c for c in pool if c not in joined]
        chance = random.Random(f"{chapter}{len(seen)}")
        chance.shuffle(taught)
        chance.shuffle(joined)
        asked_first = [c for c in pool if c["key"] in wrong][:4]
        chosen = {c["key"]: c for c in asked_first}
        for source, most in ((list(quiz), 3), ([c for c in joined if c["key"] not in seen] + [c for c in joined if c["key"] in seen], 4)):
            chosen |= {c["key"]: c for c in [c for c in source if c["key"] not in chosen][:most]}
        lessons = {c["lesson"] for c in chosen.values()}
        for check in sorted(taught, key=lambda c: (c["lesson"] in lessons, c["key"] in seen)):
            if len(chosen) < MOST_ASKED and check["key"] not in chosen:
                chosen[check["key"]] = check
        return sorted(chosen.values(), key=lambda c: c["level"])[:MOST_ASKED]

    def from_quiz(self, chapter: str, question: dict) -> dict | None:
        """A question that was computed from the code, in the form of a check. Only those with one right answer fit."""
        if question["type"] != "single" or len(question["options"]) < 3:
            return None
        home = QUIZ_SKILLS[chapter][1]
        for number, area in enumerate(self.facts.areas):
            if f"feature-{number}-{slug(area.name)}" in self.lessons and any(f"route::{r['method']} {r['pattern']}" in question["about"] for r in area.routes):
                home = f"feature-{number}-{slug(area.name)}" if chapter == "features" else home
        home = home if home in self.lessons else next(x.id for x in self.order if x.chapter == chapter)
        return {"key": f"quiz:{question['id']}", "lesson": home, "level": question["level"], "prompt": question["prompt"], "code": question["code"], "options": question["options"],
                "reasons": [question["explanation"]] * len(question["options"]), "answer": question["answer"][0], "evidence": question["evidence"]}

    def find(self, name: str) -> dict | None:
        """A question by its key."""
        _, _, rest = name.partition(":")
        lesson = rest.partition(":")[0]
        if lesson.startswith("test-"):
            return next((c for c in self.pool(lesson.removeprefix("test-")) if c["key"] == name), None)
        return next((c for c in self.content(lesson)["checks"] if c["key"] == name), None) if lesson in self.lessons else None

    def cards(self) -> list[dict]:
        return [card for lesson in self.path() for card in self.content(lesson.id)["cards"]]


def asked(name: str, lesson: str, check: Check) -> dict:
    """With its options in an order that looks random but never changes, so that the right one isn't always the first."""
    order = list(range(len(check.options)))
    random.Random(name).shuffle(order)
    return {"key": name, "lesson": lesson, "level": check.level, "prompt": check.prompt, "options": [check.options[n] for n in order],
            "reasons": [check.reasons[n] for n in order], "answer": order.index(check.answer)}


__all__ = ["CHAPTERS", "FILES", "Course", "Lesson", "Material", "key", "slug"]
