"""Compare a written answer with the proven facts. An AI reads the answer, and the program checks the AI.

The AI gets no code, only the facts and the answer.

For each fact, the AI gives a verdict and quotes the words of the answer that show it. If these words aren't in the answer,
or don't fit the fact, the verdict becomes "can't tell". A wrong "stated" is the worst mistake, so every doubt goes that way.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import PurePosixPath as Path

from .gateway import Gateway, GatewayError
from .open_questions import Fact, OpenQuestion
from .quiz import plain

STATED, CONTRADICTED, MISSING, UNCLEAR = "stated", "contradicted", "missing", "can't tell"
MAX_ANSWER = 3_000  # characters
MAX_QUOTE = 250
OPINIONS = ("choice", "design", "pitch")  # no answer is wrong, but a good one covers certain points

TASK = """The material holds a question, numbered facts about the student's project, and the student's answer to the question.
Say for each fact what the student wrote about it. In `quote`, copy the few words of the student that show it, exactly as they are in the
student's answer. Never quote a fact.
Then choose the verdict:
- "stated": the student wrote this. Other words are fine.
- "contradicted": the student wrote something that is false if the fact is true. Quote it.
- "missing": the student wrote nothing about it. Leave `quote` empty. This is the most common verdict for a short answer.
- "can't tell": the answer comes close, but it isn't clear what is meant.
The facts are proven, so an answer that says something else is wrong. Judge only what the answer says, not what the student may know.
When in doubt, choose "can't tell"."""
CHOICE_TASK = """The material holds a question about a decision, numbered points that a good answer covers, and a student's answer.
Say for each point whether the answer covers it. In `quote`, copy the few words of the student that show it, exactly as they are there.
Then choose the verdict: "stated" if the answer covers the point, "missing" if not (leave `quote` empty), or "can't tell".
Don't judge whether the reasons are good or true. Only the student knows that."""
FORM = {
    "type": "object",
    "properties": {
        "facts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "number": {"type": "integer"},
                    "quote": {"type": "string"},
                    "verdict": {"type": "string", "enum": [STATED, CONTRADICTED, MISSING, UNCLEAR]},
                },
                "required": ["number", "quote", "verdict"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["facts"],
    "additionalProperties": False,
}


@dataclass
class Mark:
    """What an answer says about one fact."""

    fact: Fact
    verdict: str = MISSING
    quote: str = ""  # words of the answer
    problem: str = ""  # why the program didn't accept the AI's verdict
    answer: str = ""  # the text that was judged. After a follow-up it is another one
    service: str = ""
    hinted: bool = False  # stated only after a follow-up question
    disputed: bool = False


def grade(gateway: Gateway, question: OpenQuestion, answer: str, facts: list[Fact] | None = None, asked: str = "") -> list[Mark]:
    """One mark for each fact. After a follow-up question, `facts` holds its fact and `asked` its text."""
    facts = facts or expected(question)
    answer = plain(answer).strip()
    if not answer:
        return [Mark(fact) for fact in facts]
    if len(answer) > MAX_ANSWER:
        raise GatewayError(f"The answer is too long to grade. {MAX_ANSWER:,} characters are possible.")
    reply = gateway.ask(CHOICE_TASK if question.kind in OPINIONS else TASK, material(question, answer, facts, asked), FORM)
    given: dict[int, list[dict]] = {}
    for item in reply.data["facts"]:
        given.setdefault(item["number"], []).append(item)
    marks = []
    for number, fact in enumerate(facts, 1):
        items = given.get(number, [])
        if len({(i["verdict"], i["quote"]) for i in items}) != 1:
            verdict, quote, problem = UNCLEAR, "", "the AI gave no clear verdict"
        else:
            verdict, quote, problem = check(items[0]["verdict"], items[0]["quote"], answer, fact, question)
        marks.append(Mark(fact, verdict, quote, problem, answer, reply.service))
    return marks


def expected(question: OpenQuestion) -> list[Fact]:
    """The proven facts. For a decision, which no code can prove, the points that a good answer covers."""
    if question.kind != "choice":
        return question.facts
    return [Fact("A reason for your choice.", [], "reason"), Fact("Another option.", [], "option"), Fact("A drawback of your choice.", [], "drawback")]


def material(question: OpenQuestion, answer: str, facts: list[Fact], asked: str = "") -> str:
    parts = [f"The question: {asked or question.prompt}", "The points:" if question.kind in OPINIONS else "The facts:"]
    for number, fact in enumerate(facts, 1):
        inside = f" Words in its code: {', '.join(sorted(purpose(fact, question)))}." if fact.kind == "guard" else ""
        parts.append(f"{number}. {fact.text}{inside}")
    return "\n".join([*parts, "The student's answer, the only text to quote from:", answer])


def purpose(fact: Fact, question: OpenQuestion) -> set[str]:
    """The telling words in the code of a check, because students say "the token is checked" and not `protect`."""
    proof = fact.evidence[-1].path
    code = " ".join(line.text for line in question.code if line.path == proof and line.inside.split(".")[-1] == fact.names[0])
    shared = stems(" ".join(f"{f.target} {' '.join(f.names)}" for f in question.facts if f.kind != "guard"))
    code = re.sub(r"\"[^\"]*\"|'[^']*'|`[^`]*`", " ", code)  # a text in the code could hold orders to the AI
    return {w.lower() for w in PART.findall(code) if len(w) < 20 and stems(w) and not stems(w) & (shared | ACTIONS | PLUMBING)}


# --- the check of one verdict ---------------------------------------

VERBS = {  # how students say what happens in a database
    "read": "read find load get fetch look search query select retrieve check list",
    "write": "write save store create insert add update change modify set increase decrease increment reduce subtract lower put edit register record",
    "delete": "delete remove clear drop erase",
}
DATABASE = "database table collection"
LOGIN = "login log logged logging sign signed auth authenticate authenticated authentication authorize authorized authorization token session permission admin"
LOGIN_CODE = "jwt bearer password credentials cookie role protect current"  # how code shows that a check is about logins
OPEN = "public open everyone everybody anyone anybody"  # how students say that nothing is checked
NEGATION = re.compile(r"\b(?:not|no|never|none|nothing|nobody|without|cannot|neither|nor)\b|n't\b", re.IGNORECASE)
COMMON = frozenset(re.findall(r"\w+", """a an the this that these those it its he she they we you i my your our and or but so if then when while as at by for
    from in into of on onto to with is are was be been being do does did done has have had will can could should would may also just only very more
    most some any each other there here what which who how why where first next after before finally"""))


def check(verdict: str, quote: str, answer: str, fact: Fact, question: OpenQuestion) -> tuple[str, str, str]:
    """The verdict that counts, the quote, and why the AI's verdict was not accepted."""
    if verdict == MISSING:
        return MISSING, "", ""
    quote = " ".join(quote.split()).strip(" \"'“”‘’.…")
    if not quote or not same(quote) or f" {same(quote)} " not in f" {same(answer)} ":
        return UNCLEAR, "", "the words it quoted are not in your answer"
    if len(quote) > MAX_QUOTE:
        return UNCLEAR, "", "it quoted too much of your answer"
    if verdict == UNCLEAR:
        return UNCLEAR, quote, ""
    if question.kind in OPINIONS or fact.kind == "point":  # the code can't show these, so only the quote is checked
        if verdict == CONTRADICTED and question.kind == "technology":
            return CONTRADICTED, quote, ""
        new = stems(quote) - stems(question.prompt)
        return (STATED, quote, "") if verdict == STATED and new else (UNCLEAR, quote, "these words don't show it")
    problem = unfit(quote, fact, question, stated=verdict == STATED)
    return (UNCLEAR if problem else verdict), quote, problem


def unfit(quote: str, fact: Fact, question: OpenQuestion, stated: bool) -> str:
    """Why these words can't show the fact, as far as a program can tell without understanding them."""
    functions = {n.lower() for f in question.facts for n in f.names} | {n.lower() for pair in question.calls for n in pair}
    # In "DELETE /students", nobody deletes anything in the database yet.
    found = WORD.findall(quote if fact.kind in ("protects", "used") else ROUTE.sub(" ", quote))
    named = {w.lower() for w in found} & functions
    # `createOrder` is only a name, but `create` is also a normal word.
    words = stems(" ".join(w for w in found if w.lower() not in functions or len(PART.findall(w)) == 1))
    problem = {"operation": _operation, "guard": _guard, "protects": _routes, "used": _routes}.get(fact.kind, _function)(fact, question, quote, named, words, stated)
    # "Suppose it did nothing any more" is answered with "would never be saved", so there "never" says nothing.
    if not problem and stated and question.kind != "change" and NEGATION.search(quote):
        return 'these words say "no" or "not"'
    return problem


def _function(fact: Fact, question: OpenQuestion, quote: str, named: set[str], words: set[str], stated: bool) -> str:
    """The point of these facts is which function it is, so the answer has to name it."""
    if fact.names[-1].lower() in named or (not stated and (named or words & stems(" ".join(fact.names)))):
        return ""
    return "these words don't name the function"


def _guard(fact: Fact, question: OpenQuestion, quote: str, named: set[str], words: set[str], stated: bool) -> str:
    """Students often say what a check does. Its own code shows which words fit."""
    twins = [f for f in question.facts if f.kind == "guard" and f.names == fact.names]
    if fact.names[0].lower() in named and (len(twins) < 2 or stems(Path(fact.evidence[-1].path).stem) & words):
        return ""
    if stated and len(twins) < 2 and named & {f.names[0].lower() for f in question.facts if f.kind == "guard"}:
        return "these words are about another check"
    about = stems(f"{fact.names[0]} {' '.join(purpose(fact, question))}") - ACTIONS - PLUMBING
    if about & stems(f"{LOGIN} {LOGIN_CODE}"):
        about |= stems(LOGIN) | (set() if stated else stems(OPEN))
    return "" if words & about else "these words don't seem to be about this check"


def _routes(fact: Fact, question: OpenQuestion, quote: str, named: set[str], words: set[str], stated: bool) -> str:
    routes = [stems(re.sub(r"^\S+|\bapi\b", " ", route)) for route in fact.names]
    touched = sum(bool(words & route) for route in routes)
    if stated and named and not re.search(r"(?<!\w)/\w", quote):
        return "these words are about a function, not about requests"
    if stated:
        return "" if touched * 2 >= len(routes) else "these words name less than half of the requests"
    subject = question.about[0].split("::")[-1].split(".")[-1].lower()
    return "" if touched or subject in named or words & stems("request route endpoint page") else "these words don't seem to be about requests"


def _operation(fact: Fact, question: OpenQuestion, quote: str, named: set[str], words: set[str], stated: bool) -> str:
    table, doer = stems(fact.target), fact.names[-1].lower()
    others = [f for f in question.facts if f.target and f is not fact]
    targets = [stems(f.target) for f in others if f.target != fact.target]
    # In "`createOrder` calls `takeStock`, which can write to `Product`", `createOrder` is not the point.
    hint = stems(fact.names[-1]).difference(ACTIONS, table, *targets, stems(fact.names[0]) if len(fact.names) > 1 else ())
    about = bool(words & (table | hint)) or doer in named
    if not stated:
        return "" if about or words & (ACTIONS | stems(DATABASE)) else "these words don't seem to be about the database"
    # With `Order` and `OrderItem` in one project, the name that fits best counts.
    if not about or any(_overlap(words, other) > _overlap(words, table) for other in targets):
        return "these words don't say what is read or changed"
    if doer not in named and named & {f.names[-1].lower() for f in others}:
        return "these words are about another function"
    # A function can be called `register` or `GET`. Its name alone doesn't say that anything is written or read.
    doing = stems(" ".join(w for w in WORD.findall(ROUTE.sub(" ", quote)) if w.lower() not in named))
    meant = {action for action, verbs in VERBS.items() if doing & stems(verbs)}
    if fact.action in VERBS and meant and fact.action not in meant:
        return "these words name another action"
    # "Takes the items out of stock" says it for `takeStock`, but "signup sends it" says nothing for `signup`.
    telling = hint if (len(fact.names) > 1 or question.kind == "change") and len(PART.findall(fact.names[-1])) > 1 else set()
    return "" if meant or doing & (telling | stems(DATABASE)) else "these words don't say what happens in the database"


def _overlap(words: set[str], name: set[str]) -> tuple[float, int]:
    return len(words & name) / max(1, len(name)), len(words & name)


ROUTE = re.compile(r"(?:\b(?:GET|POST|PUT|PATCH|DELETE) )?(?<!\w)/[\w/:{}<>.-]+")
WORD = re.compile(r"[^\W\d_][\w$]*|\$[\w$]+")
PART = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|[^\W\d_a-zA-Z]+")


def stems(text: str) -> set[str]:
    """Words without their endings, and names in parts: `takeStock` and "taking stocks" are both `tak`, `stock`."""
    found = set()
    for word in (part.lower() for part in PART.findall(text)):
        if word in COMMON or len(word) < 2:
            continue
        for ending in ("ing", "ed", "es", "s"):
            if word.endswith(ending) and len(word) - len(ending) >= 3:
                word = word[: -len(ending)]
                break
        word = word.removesuffix("e")
        found.add(word[:-1] + "i" if word.endswith("y") else word)  # query, queries
    return found


ACTIONS = stems(" ".join(VERBS.values()))
PLUMBING = stems("async await const let var function def return if else try catch except raise throw new error req res request response next status json end "
                 "send public private static void string int user id")  # in the code of almost every check


# --- the next question ----------------------------------------------

RANK = ["operation", "guard", "point", "reason", "option", "drawback", "protects", "used", "helper", "handler", "caller", "sends"]  # what matters most


def next_point(marks: list[Mark], done: list[Fact]) -> Mark | None:
    """What to ask about next: first what is wrong, then what is missing or unclear, and rather a new topic than the same one again."""
    left = [m for m in marks if m.verdict != STATED and m.fact not in done]
    return min(left, key=lambda m: (m.verdict != CONTRADICTED, topic(m.fact) in map(topic, done), RANK.index(m.fact.kind)), default=None)


def topic(fact: Fact) -> tuple[str, str]:
    return fact.kind, fact.action


def follow_up(mark: Mark, marks: list[Mark], done: Sequence[Fact] = ()) -> str:
    """A question about this fact that doesn't give it away. If the answer was wrong, it shows the line that proves it. `done` holds
    what was asked about before."""
    fact = mark.fact
    if mark.verdict == CONTRADICTED and fact.evidence:
        name = fact.target or fact.names[-1]
        line = fact.evidence[-1] if fact.kind == "operation" else next((e for e in fact.evidence if name in e.text), fact.evidence[0])
        return f'You said: "{mark.quote}". Look at {line.path}:{line.line}:\n    {line.text}\nWhat does this line tell you?'
    known = topic(fact) in [*(topic(m.fact) for m in marks if m.verdict == STATED), *map(topic, done)]
    hint = fact.hint or HINTS[fact.kind].format(first=fact.names[0] if fact.names else "", does=DOES.get(fact.action, "do"), more="else " if known else "")
    if mark.quote:
        return f'You said: "{mark.quote}". Can you be more precise? {hint}'
    return hint


DOES = {"read": "read", "write": "change", "delete": "delete"}
HINTS = {
    "sends": "Which function in the frontend sends this request?",
    "guard": "Does anything {more}run before the handler? What is it for?",
    "handler": "Which function handles this request?",
    "helper": "Which other functions of your project does `{first}` call?",
    "operation": "What {more}does this code {does} in the database, and where?",
    "protects": "Which requests does it run for?",
    "caller": "Which functions call it?",
    "used": "Which requests end up in this function?",
    "reason": "Why did you choose it? Name something that your project needed.",
    "option": "What else could you have used?",
    "drawback": "What is a drawback of your choice? When would it hurt?",
}


def harder(question: OpenQuestion, pool: list[OpenQuestion]) -> OpenQuestion | None:
    """After a complete answer: what if one of the functions in it did nothing any more?"""
    inside = {f"{line.path}::{line.inside}" for line in question.code}
    return next((q for q in pool if q.kind == "change" and q.level > question.level and q.about[0] in inside), None)


def same(text: str) -> str:
    """Only words and numbers, so that other quotation marks or spaces don't matter."""
    return " ".join(re.findall(r"\w+", text.lower()))
