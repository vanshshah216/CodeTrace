"""How good is the grading? Uses answers about the example shop, written before any AI saw them, with verdicts chosen by hand.

python eval/check_grading.py              the program's own check, without an AI
python eval/check_grading.py <folder>     the same check with the facts of real projects
python eval/check_grading.py groq [dev]   the whole grading with this AI. It asks before sending
python eval/check_grading.py groq human   the same with answers about real projects that a person marked with mark.py

With `yes` at the end it doesn't ask. What is sent then: public projects, and answers written for this test. Nothing of the user.
"""

import collections
import json
import re
import sys
from pathlib import Path

from codetrace.ai import permission
from codetrace.analyze import open_workspace
from codetrace.gateway import SERVICES, Gateway, GatewayError, Reply
from codetrace.grade import CONTRADICTED, MISSING, STATED, UNCLEAR, check, grade, stems
from codetrace.open_questions import OpenQuestion, build_open_questions

HERE = Path(__file__).parent
RESULTS = HERE / "results"
FULL = {"S": STATED, "C": CONTRADICTED, "M": MISSING, "U": UNCLEAR}
QUESTIONS = build_open_questions(open_workspace(HERE.parent.parent / "guides/source/example"))


def cases(which: str) -> list[tuple]:
    """(question, answer, [(right verdict, the words that show it)] for each fact)."""
    if which == "human":
        marks = json.loads((HERE / "human_marks.json").read_text("utf-8"))
        items = json.loads((HERE / "data" / "human_questions.json").read_text("utf-8"))
        return [(OpenQuestion.from_dict(i["question"]), i["answer"], [(v, "") for v in marks[i["id"]]]) for i in items if i["id"] in marks]
    found = []
    for item in json.loads((HERE / "answers.json").read_text("utf-8")):
        if which in ("", item["set"]):
            question = next(q for q in QUESTIONS if item["question"] in q.prompt and q.kind != "choice")
            assert len(question.facts) == len(item["facts"]), item["question"]
            found.append((question, item["answer"], [(FULL[f[0]], f[2:]) for f in item["facts"]]))
    return found


def parts(answer: str) -> list[str]:
    """Everything a flattering AI could quote: the answer, its sentences, and the parts between commas and "and"."""
    sentences = re.split(r"(?<=[.])\s+", answer)
    return list(dict.fromkeys([answer, *sentences, *(p for s in sentences for p in re.split(r",\s*|\s+(?:and|but|so|then)\s+", s) if p)]))


def without_ai(which: str) -> None:
    right, lowered, praise, passed = 0, [], 0, []
    for question, answer, facts in cases(which):
        for fact, (verdict, words) in zip(question.facts, facts, strict=True):
            if verdict in (STATED, CONTRADICTED):
                right += 1
                got, _, problem = check(verdict, words, answer, fact, question)
                if got != verdict:
                    lowered.append(f"{verdict}: {fact.text} | {words} | {problem}")
            if verdict != STATED:
                praise += 1
                kept = [p for p in parts(answer) if check(STATED, p, answer, fact, question)[0] == STATED]
                if kept:
                    passed.append(f"really {verdict}: {fact.text} | {min(kept, key=len)}")
    print(f"An AI that is always right: {len(lowered)} of {right} verdicts become \"can't tell\"", *lowered, sep="\n  ")
    print(f"An AI that always says \"stated\" and picks the best words: {len(passed)} of {praise} wrong verdicts pass", *passed, sep="\n  ")


def in_own_words(fact) -> str:
    """A short true sentence about a fact, the way a student could write it."""
    name = fact.names[-1]
    if fact.kind == "operation":
        verb = {"read": "loads", "write": "saves", "delete": "removes"}.get(fact.action, "queries")
        return f"{name} {verb} the {fact.target}"
    return {"sends": f"{name} sends it", "guard": f"first {name} runs", "handler": f"{name} takes over", "helper": f"it uses {name}",
            "caller": f"{name} needs it"}.get(fact.kind, "it is used by " + " and ".join(fact.names))


def on_projects(folder: Path) -> None:
    kept, passed, total, examples = collections.Counter(), collections.Counter(), collections.Counter(), []
    for project in sorted(p for p in folder.iterdir() if p.is_dir()):
        for question in build_open_questions(open_workspace(project)):
            said = [in_own_words(fact) for fact in question.facts]
            for fact, own in zip(question.facts, said, strict=True):
                total[fact.kind] += 1
                kept[fact.kind] += check(STATED, own, own, fact, question)[0] == STATED
                # "removeUser removes the User" does say that `removeUser` handles the request, so it is no wrong praise.
                same = [fact.kind != "operation" and fact.names[-1] in other.names for other in question.facts]
                others = [s for s, fair in zip(said, same, strict=True) if s != own and not fair]
                wrong = next((s for s in others if check(STATED, s, ". ".join(others), fact, question)[0] == STATED), None)
                passed[fact.kind] += wrong is not None
                if wrong or check(STATED, own, own, fact, question)[0] != STATED:
                    examples.append(f"{project.name[:20]}: {fact.text} | {'praised for: ' + wrong if wrong else 'lost: ' + own}")
    if not total:
        sys.exit("No open questions in these projects.")
    for kind, number in total.items():
        print(f"{kind:<10} {number:>5} facts   true sentence kept {kept[kind] / number:>6.1%}   praised although left out {passed[kind] / number:>6.1%}")
    print(f"{'all':<10} {total.total():>5} facts   true sentence kept {kept.total() / total.total():>6.1%}   "
          f"praised although left out {passed.total() / total.total():>6.1%}", *examples[:: max(1, len(examples) // 25)], sep="\n  ")


def by_words(answer: str, fact) -> str:
    """The simple method to beat: at least half of the words of the fact are in the answer."""
    wanted = stems(" ".join([*fact.names, fact.target])) or stems(fact.text)
    return STATED if len(wanted & stems(answer)) * 2 >= len(wanted) else MISSING


def agreed(service, text: str, removed: int) -> bool:
    return "yes" in sys.argv or permission(service, text, removed)


class Listening(Gateway):
    """Remembers what the AI itself said, before the program checked it."""

    def ask(self, *args) -> Reply:
        self.last = super().ask(*args)
        return self.last


def keep(name: str, verdicts: list[dict]) -> None:
    """Every single verdict, so that a result can be checked later without asking the AI again."""
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"{name}.json").write_text(json.dumps(verdicts, indent=1, ensure_ascii=False) + "\n", "utf-8", newline="\n")


def with_ai(service: str, which: str) -> collections.Counter:
    gateway = Listening(agreed, [SERVICES[service]])
    table, alone, simple = collections.Counter(), collections.Counter(), collections.Counter()
    verdicts = []
    for question, answer, facts in cases(which):
        try:
            marks = grade(gateway, question, answer)
        except GatewayError as error:
            print(f"  {question.prompt[:60]}: {error}")
            continue
        said = {item["number"]: item["verdict"] for item in gateway.last.data["facts"]}
        for number, (mark, (verdict, _)) in enumerate(zip(marks, facts, strict=True), 1):
            table[verdict, mark.verdict] += 1
            alone[verdict, said.get(number, UNCLEAR)] += 1
            verdicts.append({"question": question.prompt, "answer": answer, "fact": mark.fact.text, "right": verdict,
                             "ai": said.get(number, UNCLEAR), "codetrace": mark.verdict, "quote": mark.quote, "problem": mark.problem})
            simple[verdict, by_words(answer, mark.fact)] += 1
            if mark.verdict != verdict:
                print(f"  {verdict} -> {mark.verdict}: {mark.fact.text} | {mark.quote} | {mark.problem}", flush=True)
    keep(f"{service}-{which or 'all'}", verdicts)
    report((service, table), (f"{service} without the program's check", alone), ("only words", simple))
    return table


def report(*results: tuple[str, collections.Counter]) -> None:
    for name, counts in results:
        said = sum(n for (_, got), n in counts.items() if got == STATED)
        wrong = sum(n for (real, got), n in counts.items() if got == STATED != real)
        same = sum(n for (real, got), n in counts.items() if real == got)
        print(f"\n{name}: {same} of {counts.total()} verdicts right. \"Stated\" was wrong {wrong} of {said} times.")
        print("really \\ says " + "".join(f"{v:>14}" for v in FULL.values()))
        for real in FULL.values():
            print(f"{real:<14}" + "".join(f"{counts[real, got]:>14}" for got in FULL.values()))


if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if a in SERVICES]
    which = next((a for a in sys.argv[1:] if a in ("dev", "test", "human")), "")
    folders = [Path(a) for a in sys.argv[1:] if Path(a).is_dir()]
    if names:
        with_ai(names[0], which)
    elif folders:
        on_projects(folders[0])
    else:
        without_ai(which)
