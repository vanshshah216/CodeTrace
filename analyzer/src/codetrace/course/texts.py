"""Reads the lessons of this folder.

`# name` begins a lesson, `## part` a part of it. Lines before the first part are its settings, such as `needs: http, json`.
In `## cards`, Q: and A: follow each other. In `## check`, `?` is a question, `+` its right option and `-` a wrong one, each with `| why`.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from importlib.resources import files

FILES = {"basics": "basics", "code": "idea", "screen": "idea", "server": "idea", "data": "idea", "safety": "idea", "design": "idea", "work": "idea", "tech": "tech"}
LINES = ("steps", "mistakes", "remember")  # one entry in each line


@dataclass
class Check:
    prompt: str
    options: list[str]
    reasons: list[str]  # one for each option
    answer: int
    level: int = 1
    needs: list[str] = field(default_factory=list)


@dataclass
class Text:
    name: str
    form: str  # basics, idea, tech
    settings: dict[str, str] = field(default_factory=dict)
    parts: dict[str, list[str]] = field(default_factory=dict)  # paragraphs, or lines
    words: dict[str, str] = field(default_factory=dict)
    code: str = ""
    cards: list[tuple[str, str]] = field(default_factory=list)
    checks: list[Check] = field(default_factory=list)

    @property
    def needs(self) -> list[str]:
        return split(self.settings.get("needs", ""))


def split(text: str) -> list[str]:
    return [item.strip() for item in text.split(",") if item.strip()]


def sections(source: str) -> list[tuple[str, dict[str, str], dict[str, str]]]:
    """Each lesson of a file as (name, settings, parts)."""
    found: list[tuple[str, dict[str, str], dict[str, str]]] = []
    part = ""
    for line in source.splitlines():
        if line.startswith("# "):
            found.append((line[2:].strip(), {}, {}))
            part = ""
        elif line.startswith("## "):
            part = line[3:].strip()
            found[-1][2][part] = ""
        elif part:
            found[-1][2][part] += line + "\n"
        elif line.strip():
            name, _, value = line.partition(":")
            found[-1][1][name.strip()] = value.strip()
    return found


def checks_in(source: str) -> list[Check]:
    found: list[Check] = []
    for line in filter(None, map(str.strip, source.splitlines())):
        sign, text = line[0], line[2:].strip()
        if sign == "?":
            found.append(Check(text, [], [], -1))
        elif sign == "!":  # `! level: 2`, `! needs: http, rest`
            name, _, value = text.partition(":")
            if name == "level":
                found[-1].level = int(value)
            else:
                found[-1].needs = split(value)
        else:
            option, _, reason = text.partition(" | ")
            if sign == "+":
                found[-1].answer = len(found[-1].options)
            found[-1].options.append(option.strip())
            found[-1].reasons.append(reason.strip())
    return found


def cards_in(source: str) -> list[tuple[str, str]]:
    lines = [line for line in source.splitlines() if line.strip()]
    return [(question[2:].strip(), answer[2:].strip()) for question, answer in zip(lines[::2], lines[1::2], strict=True)]


def read(source: str, form: str) -> list[Text]:
    texts = []
    for name, settings, parts in sections(source):
        text = Text(name, form, settings)
        for part, body in parts.items():
            body = body.strip("\n")
            if part == "cards":
                text.cards = cards_in(body)
            elif part == "check":
                text.checks = checks_in(body)
            elif part == "code":
                text.code = body
            elif part == "words":
                text.words = {word.strip(): meaning.strip() for word, _, meaning in (line.partition(":") for line in body.splitlines() if line.strip())}
            elif part == "flow":
                text.parts[part] = [step.strip() for step in body.split("|")]
            elif part in LINES:
                text.parts[part] = [line.strip() for line in body.splitlines() if line.strip()]
            else:
                text.parts[part] = [" ".join(p.split()) for p in body.split("\n\n") if p.strip()]
        texts.append(text)
    return texts


def folder(name: str) -> str:
    return (files("codetrace") / "course" / name).read_text("utf-8")


TEXTS: dict[str, Text] = {text.name: text for name, form in FILES.items() for text in read(folder(f"{name}.md"), form)}
IDEAS: dict[str, dict] = {idea["id"]: idea for idea in json.loads((files("codetrace") / "ideas.json").read_text("utf-8"))["ideas"]}
TOOLS: dict[str, dict] = json.loads((files("codetrace") / "lessons.json").read_text("utf-8"))
