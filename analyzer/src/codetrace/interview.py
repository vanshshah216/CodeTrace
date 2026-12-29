"""`codetrace interview`: answer in your own words, then see which of the proven facts were in your answer."""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Callable
from pathlib import Path

from . import disputes
from .ai import permission
from .analyze import open_workspace
from .explain import Explanation, explain
from .gateway import SERVICES, Gateway, GatewayError
from .grade import CONTRADICTED, MISSING, STATED, UNCLEAR, Mark, follow_up, grade, harder, next_point
from .ingest import IngestError, open_project
from .isolate import run_limited
from .open_questions import OpenQuestion, build_open_questions
from .quiz import pick, plain

CHOICE = "Only you know the answer. A good one gives a reason, names another option, and admits a drawback."
FOLLOW_UPS = 2


def read_open_questions(root: str) -> list[dict]:
    """Runs in the separate process."""
    return [q.to_dict() for q in build_open_questions(open_workspace(root))]


def interview(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="codetrace interview", description="Answer open questions about a project.")
    parser.add_argument("source", help="project folder, ZIP file or GitHub link")
    parser.add_argument("--count", type=int, default=3, metavar="N", help="questions to ask (default 3)")
    parser.add_argument("--find", metavar="TEXT", help='only questions with this text, such as "POST /api/orders"')
    parser.add_argument("--seed", type=int, metavar="N", help="repeat the same choice of questions")
    parser.add_argument("--facts", action="store_true", help="print questions with their facts instead of asking")
    parser.add_argument("--ai", choices=SERVICES, help="let this AI compare your answers with the facts. It asks before sending")
    options = parser.parse_args(argv)
    gateway = None
    if options.ai:
        service = SERVICES[options.ai]
        if not service.ready:
            print(f"Error: There is no key in the environment variable {service.key_name}.", file=sys.stderr)
            return 2
        gateway = Gateway(permission, [service])
    try:
        with open_project(options.source) as root:
            pool = [OpenQuestion.from_dict(q) for q in run_limited(read_open_questions, str(root))]
    except IngestError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    questions = [q for q in pool if not options.find or options.find.lower() in q.prompt.lower()]
    if not questions:
        print("No open question fits. Nothing could be proven well enough, or --find is too narrow.")
        return 1
    chosen = pick(questions, options.count, options.seed)
    print(f"Open questions: {len(questions)}. Asking {len(chosen)}.")
    if options.facts:
        for number, question in enumerate(chosen, 1):
            print(plain(f"\n--- {number} of {len(chosen)} ---\n{question.prompt}\n{facts(question)}"))
    else:
        Interview(gateway, pool).run(chosen)
    return 0


class Stop(Exception):
    """The user wants to end the interview."""


class Interview:
    def __init__(self, gateway: Gateway | None, pool: list[OpenQuestion], ask: Callable[[str], str] = input,
                 say: Callable[[str], None] = print, folder: Path = disputes.FOLDER):
        """`pool` holds all questions of the project, for a harder one after a complete answer. `folder` is for disputes."""
        self.gateway, self.pool, self.folder = gateway, pool, folder
        self._ask, self._say = ask, say
        self.asked: set[str] = set()
        self.marks: list[Mark] = []

    def run(self, questions: list[OpenQuestion]) -> None:
        try:
            for number, question in enumerate(questions, 1):
                if question.id not in self.asked:
                    self.one(question, f"--- {number} of {len(questions)} ---")
        except Stop:
            pass
        proven = [m for m in self.marks if m.fact.evidence and not m.disputed]
        if proven:
            self.say(f"\nIn this interview you covered {count(proven, STATED)} of {len(proven)} proven facts{helped(proven)}.")

    def one(self, question: OpenQuestion, title: str, deeper: bool = True) -> None:
        self.asked.add(question.id)
        self.say(f"\n{title}\n{question.prompt}")
        answer = self.read()
        marks = self.judge(question, answer) if self.gateway else None
        if marks is None:
            self.say(facts(question))
            return
        complete = all(m.verdict == STATED for m in marks)
        self.marks += marks
        done: list = []
        while len(done) < FOLLOW_UPS and (mark := next_point(marks, done)):
            asked = follow_up(mark, marks, done)
            done.append(mark.fact)
            self.say(f"\n  Follow-up {len(done)}: " + asked.replace("\n", "\n  "))
            again = self.judge(question, self.read(), [mark.fact], asked)
            if not again:
                break
            if again[0].verdict != MISSING:  # an empty reply doesn't make the first one worse
                mark.verdict, mark.quote, mark.problem, mark.answer = again[0].verdict, again[0].quote, again[0].problem, again[0].answer
                mark.hinted = mark.verdict == STATED
        self.say(result(question, marks))
        self.talk_about(question, marks)
        if complete and deeper and (next_one := harder(question, [q for q in self.pool if q.id not in self.asked])):
            self.one(next_one, "--- That was complete. A harder one ---", deeper=False)

    def judge(self, question: OpenQuestion, answer: str, only: list | None = None, asked: str = "") -> list[Mark] | None:
        try:
            return grade(self.gateway, question, answer, only, asked)
        except GatewayError as error:
            self.say(f"  Not graded: {error}")
            return None

    def talk_about(self, question: OpenQuestion, marks: list[Mark]) -> None:
        """After the result, the user can disagree or ask for an explanation."""
        while True:
            choice = self.ask("\n  Enter: go on.  D and a number: I disagree." + ("  E: explain the code." if question.facts else "") + "  Q: stop.  > ")
            if choice.lower() == "q":
                raise Stop
            if not choice:
                return
            if choice.lower() == "e" and question.facts:
                self.say("  The AI is reading the code ...")
                try:
                    self.say(described(explain(self.gateway, question)))
                except GatewayError as error:
                    self.say(f"  No explanation: {error}")
            elif (found := re.fullmatch(r"[dD]\s*(\d{1,2})", choice)) and 1 <= int(found[1]) <= len(marks):
                self.disagree(question, marks[int(found[1]) - 1])
            else:
                self.say(f"  That is not possible here. For example, D 1 disagrees with number 1 of {len(marks)}.")

    def disagree(self, question: OpenQuestion, mark: Mark) -> None:
        wrong = "verdict"
        if mark.fact.evidence:
            self.say(shown(mark, "  "))
            while (reply := self.ask("  What is wrong? F: the fact itself.  V: the verdict about my answer.  Enter: nothing.  > ").lower()) not in ("f", "v", ""):
                pass
            if not reply:
                return
            wrong = "fact" if reply == "f" else "verdict"
        mark.disputed = True
        saved = disputes.save(mark, question.prompt, wrong, self.folder)
        self.say("  It no longer counts." + (" The case is saved on this computer. `codetrace ai disputes` shows it." if saved else " The case could not be saved."))

    # --- typing and printing

    def say(self, text: str) -> None:
        self._say(plain(text))

    def ask(self, text: str) -> str:
        try:
            return self._ask(text).strip()
        except (EOFError, KeyboardInterrupt):
            raise Stop from None

    def read(self) -> str:
        """Several lines, until an empty one."""
        self.say("  Answer in your own words. An empty line ends the answer, Q stops.")
        lines: list[str] = []
        while line := self.ask("  > "):
            if line.lower() == "q" and not lines:
                raise Stop
            lines.append(line)
        return "\n".join(lines)


def count(marks: list[Mark], verdict: str) -> int:
    return sum(m.verdict == verdict for m in marks)


def helped(marks: list[Mark]) -> str:
    """A fact that was only named after a hint is worth less in a real interview, so the sum says how many there are."""
    hinted = sum(m.hinted for m in marks)
    return f", {hinted} of them after a hint" if hinted else ""


def result(question: OpenQuestion, marks: list[Mark]) -> str:
    covered = f"\n  You covered {count(marks, STATED)} of {len(marks)}"
    if question.kind == "choice":
        lines = [f"{covered} points of a good answer{helped(marks)}. Whether your reasons are right, only you can judge."]
    else:
        lines = [f"{covered} proven facts{helped(marks)}. An AI compared them with your answer, so a verdict can be wrong.",
                 "  Anything else you said was not checked."]
    return "\n".join([*lines, *(shown(mark, f"  {number}. ") for number, mark in enumerate(marks, 1))])


def shown(mark: Mark, start: str) -> str:
    verdict = {STATED: "Stated", CONTRADICTED: "Contradicted", MISSING: "Missing", UNCLEAR: "Can't tell"}[mark.verdict]
    lines = [f"{start}[{verdict}{' after a hint' if mark.hinted else ''}] {mark.fact.text}"]
    if mark.quote:
        lines.append(f'       You said: "{mark.quote}"')
    if mark.problem:
        lines.append(f"       Why it is unclear: {mark.problem}.")
    lines += [f"       {e.path}:{e.line}  {e.text}" for e in mark.fact.evidence[:4]]
    return "\n".join(lines)


def facts(question: OpenQuestion) -> str:
    if not question.facts:
        return f"  {CHOICE}"
    lines = [f"  The code proves {len(question.facts)} facts. How many were in your answer? There can be more that it doesn't prove."]
    for number, fact in enumerate(question.facts, 1):
        lines.append(f"  {number}. {fact.text}")
        lines += [f"       {e.path}:{e.line}  {e.text}" for e in fact.evidence[:4]]
    return "\n".join(lines)


def described(explanation: Explanation) -> str:
    dropped = len(explanation.dropped)
    if not explanation.sentences:
        return "  The AI's explanation was not usable: no sentence matched the code."
    lines = [f"  Explanation by {explanation.service}. Its names and lines were compared with the code. Its meaning can still be wrong:"]
    for sentence in explanation.sentences:
        lines.append(f"  - {sentence.text}")
        lines.append("       " + ", ".join(f"{line.path}:{line.line}" for line in sentence.lines))
    if dropped:
        lines.append(f"  {dropped} more {'sentence' if dropped == 1 else 'sentences'} didn't match the code and {'was' if dropped == 1 else 'were'} left out.")
    return "\n".join(lines)
