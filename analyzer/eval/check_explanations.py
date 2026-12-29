"""How well does the check of AI sentences work? No AI is needed.

Takes sentences that are proven, checks that they pass, then makes each one wrong and checks that it is dropped.
Run: python eval/check_explanations.py <folder with projects>
"""

import collections
import random
import sys
from pathlib import Path

from codetrace.analyze import open_workspace
from codetrace.explain import check
from codetrace.open_questions import build_open_questions

rng = random.Random(3)


def main() -> None:
    result: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    examples = collections.defaultdict(list)

    def count(kind: str, text: str, refs: list[str], question) -> None:
        _, problem = check(text, refs, question)
        result[kind]["dropped" if problem else "kept"] += 1
        examples[kind, bool(problem)].append(f"{text}  {refs}  {problem}")

    for folder in sorted(p for p in Path(sys.argv[1]).iterdir() if p.is_dir()):
        questions = [q for q in build_open_questions(open_workspace(folder)) if q.facts]
        functions = sorted({line.inside for q in questions for line in q.code if line.inside})
        for q in questions:
            place = {(line.path, line.line): line.ref for line in q.code}
            for fact in q.facts:
                refs = [place[e.path, e.line] for e in fact.evidence if (e.path, e.line) in place][-6:]
                name = next((n for n in fact.text.split("`")[1::2] if n in functions), None)
                if not name or not refs or "requests" in fact.text:
                    continue
                count("true", fact.text, refs, q)
                shown = {line.inside for line in q.code} | {w for line in q.code for w in line.text.replace("(", " ").split()}
                others = [f for f in functions if f not in shown and not any(f in line.text for line in q.code)]
                if others:
                    count("a function from elsewhere", fact.text.replace(f"`{name}`", f"`{rng.choice(others)}`"), refs, q)
                count("an invented name", fact.text.replace(f"`{name}`", f"`{name}Safely`"), refs, q)
                count("an invented number", fact.text[:-1] + ", or it returns 418.", refs, q)
                far = [line.ref for line in q.code if line.path not in {e.path for e in fact.evidence}]
                if far:
                    count("lines from another file", fact.text, [rng.choice(far)], q)
                called = fact.text.split("`")
                if " calls `" in fact.text and len(called) >= 5 and called[2] == " calls ":
                    called[1], called[3] = called[3], called[1]
                    count("caller and called function swapped", "`".join(called), refs, q)
                count("a wrong meaning", fact.text[:-1] + ", unless the user is an admin.", refs, q)
    for kind, counter in result.items():
        total = counter.total()
        print(f"{kind:<36} {total:>5} sentences, {counter['dropped'] / total:>6.1%} dropped")
    for key in (("true", True), ("a function from elsewhere", False), ("lines from another file", False)):
        for text in examples[key][:: max(1, len(examples[key]) // 6)][:6]:
            print(f"  [{key[0]}, {'dropped' if key[1] else 'kept'}] {text[:260]}")


main()
