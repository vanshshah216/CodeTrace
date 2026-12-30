"""Does the AI judge answers like a person does? Uses two public sets of student answers that people have marked.

uv run --with pyarrow python eval/check_public.py groq 40     40 answers, the same number of each mark. It asks before sending,
                                                               except with `yes` at the end

SciEntsBank and Beetle (https://huggingface.co/datasets/nkazi/SciEntsBank, .../Beetle), CC BY 4.0, come from
Dzikovska et al., SemEval-2013 Task 7. Put their files into eval/data/SciEntsBank and eval/data/Beetle.
They are about school science, not code. So only the AI and the check of quotes are measured, not the check that quotes fit a fact.
"""

import collections
import random
import sys
from pathlib import Path

from check_grading import agreed, keep, report

from codetrace.gateway import SERVICES, Gateway, GatewayError
from codetrace.grade import CONTRADICTED, FORM, MISSING, STATED, TASK, UNCLEAR, same, stems

DATA = Path(__file__).parent / "data"
# Their marks: 0 correct, 1 contradictory, 2 partly correct, 3 off topic, 4 no content. "Partly" fits no verdict of ours exactly.
MARKS = {0: STATED, 1: CONTRADICTED, 2: UNCLEAR, 3: MISSING, 4: MISSING}


def sample(number: int) -> list[tuple[str, dict]]:
    """The same number from both sets and of each mark, only from questions that nobody could tune with."""
    from pyarrow import parquet

    rng, chosen = random.Random(7), []
    for name in ("SciEntsBank", "Beetle"):
        rows = parquet.read_table(DATA / name / "data" / "test-uq-00001.parquet").to_pylist()
        for mark in (STATED, CONTRADICTED, UNCLEAR, MISSING):
            chosen += [(name, row) for row in rng.sample([r for r in rows if MARKS[r["label"]] == mark], number // 8)]
    rng.shuffle(chosen)
    return chosen


def request(row: dict) -> str:
    return (
        f"The question: {row['question']}\nThe facts:\n1. {row['reference_answer']}\n"
        f"The student's answer, the only text to quote from:\n{row['student_answer']}"
    )


def main(service: str, number: int) -> None:
    gateway = Gateway(agreed, [SERVICES[service]])
    table, simple, verdicts = collections.Counter(), collections.Counter(), []
    for name, row in sample(number):
        real, answer = MARKS[row["label"]], row["student_answer"]
        try:
            items = gateway.ask(TASK, request(row), FORM).data["facts"]
        except GatewayError as error:
            print(f"  {row['id']}: {error}")
            continue
        verdict, quote = (items[0]["verdict"], same(items[0]["quote"])) if len(items) == 1 else (UNCLEAR, "")
        if verdict != MISSING and (not quote or f" {quote} " not in f" {same(answer)} "):
            verdict = UNCLEAR
        table[real, verdict] += 1
        verdicts.append({"set": name, "id": row["id"], "person": real, "codetrace": verdict, "quote": quote})
        wanted = stems(row["reference_answer"])
        simple[real, STATED if len(wanted & stems(answer)) * 2 >= len(wanted) else MISSING] += 1
        if verdict == STATED != real:
            print(f"  {name}, a person said {real}: {row['reference_answer']} | {answer}", flush=True)
    keep(f"{service}-public", verdicts)
    report((service, table), ("only words", simple))


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in SERVICES:
        sys.exit(__doc__)
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 40)
