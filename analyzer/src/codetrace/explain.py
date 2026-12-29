"""Let an AI explain the code behind an open question, and drop every sentence that its lines don't support.

The check compares names, numbers and quoted texts with the cited lines. It can't judge the meaning of a sentence.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .gateway import Gateway
from .open_questions import CodeLine, OpenQuestion

TASK = """The material holds a topic, facts that are proven, and lines of code. Every line starts with its number: a letter and digits.
Explain the topic to the student who wrote the project, in 3 to 8 short sentences, in the order things happen.
Each sentence makes one point. List in `lines` the numbers of the 1 to 4 lines of code that show it.
Say only what these lines do now. Don't guess what would happen in another case, and don't praise or judge the code.
Write names exactly as in the code, between backticks."""
FORM = {
    "type": "object",
    "properties": {
        "sentences": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"lines": {"type": "array", "items": {"type": "string"}}, "text": {"type": "string"}},
                "required": ["lines", "text"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["sentences"],
    "additionalProperties": False,
}
MAX_LINES = 6  # cited by one sentence. With many lines, almost any name could be found on one of them
MAX_LENGTH = 400
MAX_SENTENCES = 12

# `(A12, A13)` or `on line A12` in the text itself. The user sees real places instead.
REFERENCE = re.compile(r"\s*(?:[(\[](?:see |lines? )*{0}[)\]]|\b(?:on|in|at|see) lines? {0})".format(r"[A-Z]\d+(?:\s?(?:-|to|,|and)\s?[A-Z]?\d+)*"))
NAME = r"(?:[^\W\d]|\$)[\w$]*"  # in any alphabet
WORD = re.compile(rf"{NAME}|\d+")
GUESS = re.compile(r"\b(?:would|might|probably|presumably|perhaps|likely)\b", re.IGNORECASE)
# No line of code can prove such a sentence, and an order hidden in the project could ask for it.
VERDICT = re.compile(r"\b(?:perfect(?:ly)?|excellent|flawless(?:ly)?|well[- ](?:written|designed|structured)|best practices?|bugs?|(?:in)?secure(?:ly)?|"
                     r"(?:un)?safe(?:ly)?|vulnerab\w+)\b", re.IGNORECASE)
MARKED = re.compile(r"`([^`]+)`|\"([^\"]+)\"|“([^”]+)”")
# Words that are names even without backticks: `takeStock`, `user_id`, `OrderItem`, `save()`, `req.user`, `/api/orders`
NAMED = re.compile(rf"[A-Za-z$]*[a-z\d][A-Z][\w$]*|\w+_\w+|{NAME}(?=\()|{NAME}(?:\.{NAME})+|(?<!\w)/[\w/:{{}}.-]+|\b\d+\b")
# "the search function", "the method search": a name if the project has such a function
SPOKEN = re.compile(r"\b([\w$]+) (?:function|method|handler)\b|\b(?:function|method|handler) ([\w$]+)")
# "`a` then calls `b`": who calls whom is in the map
CALLS = re.compile(r"`(?:[\w$]+\.)*([\w$]+)(?:\(\))?`[^`.;]{0,60}\b(?:calls?|invokes?|runs?|triggers?|executes?)\b[^`.;]{0,40}`(?:[\w$]+\.)*([\w$]+)(?:\(\))?`")


@dataclass
class Sentence:
    text: str
    lines: list[CodeLine]


@dataclass
class Explanation:
    sentences: list[Sentence]
    dropped: list[tuple[str, str]]  # (text, reason)
    service: str
    saved: bool


def explain(gateway: Gateway, question: OpenQuestion) -> Explanation:
    reply = gateway.ask(TASK, material(question), FORM)
    kept, dropped = [], []
    for number, item in enumerate(reply.data["sentences"]):
        lines, problem = check(item["text"], item["lines"], question)
        if not problem and number >= MAX_SENTENCES:
            problem = "the explanation is too long"
        if problem:
            dropped.append((item["text"][:MAX_LENGTH], problem))
        else:
            kept.append(Sentence(" ".join(REFERENCE.sub("", item["text"]).split()), lines))
    return Explanation(kept, dropped, reply.service, reply.saved)


def material(question: OpenQuestion) -> str:
    parts = ["The topic: " + question.topic, "Proven facts:", *(f"- {fact.text}" for fact in question.facts), "The code:"]
    path = ""
    for line in question.code:
        if line.path != path:
            path = line.path
            parts.append(f"File {path}")
        parts.append(f"{line.ref}  {line.text}")
    return "\n".join(parts)


def check(text: str, references: list[str], question: OpenQuestion) -> tuple[list[CodeLine], str]:
    """The cited lines, and the reason to drop the sentence, if there is one."""
    lines, unknown = cited(references, question.code)
    if unknown:
        return lines, f"it cites {unknown}, which was not shown"
    if not lines:
        return lines, "it cites no line"
    if len(text) > MAX_LENGTH:
        return lines, "it is too long"
    if GUESS.search(MARKED.sub(" ", text)):
        return lines, "it is a guess"
    if VERDICT.search(MARKED.sub(" ", text)):
        return lines, "it judges the code"
    models = set(question.names)
    wanted = names(REFERENCE.sub("", text), models, {line.inside.split(".")[-1] for line in question.code})
    # The routes in the facts are proven, so a sentence may name them anywhere.
    proven = " ".join([question.topic, *(fact.text for fact in question.facts)])
    route = words(" ".join(re.findall(r"`([A-Z]+ /[^`]*)`", proven)), models)
    if len(lines) > MAX_LINES:
        # Often the whole function. The first line with each name is enough as proof, but only within one function.
        if len({(line.path, line.inside) for line in lines}) > 1 or not lines[0].inside:
            return lines, "it cites too many lines"
        needed = {word for name in wanted for word in words(name, models)}
        first = [next((line for line in lines if word in words(line.text, models)), lines[0]) for word in sorted(needed)]
        lines = list({line.ref: line for line in first or lines}.values())
        if len(lines) > MAX_LINES:
            return lines, "it cites too many lines"
    functions = {(line.path, line.inside) for line in lines if line.inside}
    nearby = [line for line in question.code if (line.path, line.inside) in functions]
    for name in wanted:
        for word in words(name, models) - route:
            if any(word in on(line, models) for line in lines):
                continue
            # An AI often cites a line close to the right one. In the same function, the right one can be found.
            right = next((line for line in nearby if word in words(line.text, models)), None)
            if not right or len(lines) == MAX_LINES:
                return lines, f"`{name}` is not on the cited lines"
            lines.append(right)
    if not any(word in on(line, models) for line in lines for name in wanted for word in words(name, models)):
        return lines, "it names nothing from the cited lines"
    for caller, called in CALLS.findall(text):
        if [called, caller] in question.calls and [caller, called] not in question.calls:
            return lines, f"in the code, `{called}` calls `{caller}`"
    return sorted(lines, key=lambda line: (line.ref[0], line.line)), ""


def words(text: str, models: set[str]) -> set[str]:
    """Capitals only count for classes and models: `Order` is not `order`, but `Authorization` is `authorization`."""
    return {w if w in models else w.lower() for w in WORD.findall(text)}


def on(line: CodeLine, models: set[str]) -> set[str]:
    return words(f"{line.text} {line.inside} {line.path} {line.uses}", models)


def names(text: str, models: set[str], functions: set[str] = frozenset()) -> list[str]:
    """Everything in a sentence that can be compared with code."""
    marked = [next(filter(None, found)) for found in MARKED.findall(text)]
    rest = MARKED.sub(" ", text)
    plain = [w for w in re.findall(r"[A-Z][\w$]*", rest) if w in models]
    plain += [w for pair in SPOKEN.findall(rest) for w in pair if w in functions]
    return list(dict.fromkeys([*marked, *NAMED.findall(rest), *plain]))


def cited(references: list[str], code: list[CodeLine]) -> tuple[list[CodeLine], str]:
    """`["A12", "B3-B5"]` as lines, and the first reference that doesn't exist."""
    by_ref = {line.ref: line for line in code}
    found: dict[str, CodeLine] = {}
    for reference in references[:50]:
        span = re.fullmatch(r"\s*([A-Z])(\d{1,6})(?:\s*-\s*\1?(\d{1,6}))?\s*", reference)
        if not span:
            return list(found.values()), "something that is not a line"
        letter, first, last = span[1], int(span[2]), int(span[3] or span[2])
        if f"{letter}{first}" not in by_ref or f"{letter}{last}" not in by_ref:
            return list(found.values()), reference.strip()
        found |= {line.ref: line for line in code if line.ref[0] == letter and first <= line.line <= last}
    return list(found.values()), ""
