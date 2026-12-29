r"""Measures the grading with a real AI, in the order that keeps the result honest. For the terminal that has the key:

    & .\eval\measure.ps1            about 15 minutes with Groq's free plan

1. The practice answers. They were there while the rules were written, so they only show whether the rules work with this AI.
2. The test answers and the public sets, which nobody could tune with. They follow only if step 1 is good. If it isn't, the rules
   have to change first, and answers that were already used for that could not prove anything any more.
3. The answers that a person marked with mark.py, if there are marks.

What is sent: facts about public projects, and answers written for this test. Nothing of the user. Replies are saved, so after a
break the same command goes on where it stopped.
"""

import sys
import time
from functools import partial

import check_grading
import check_public
from check_grading import HERE, STATED, cases

from codetrace.gateway import SERVICES, Gateway, GatewayError
from codetrace.grade import FORM, TASK, grade

BAR = 0.05  # how often "stated" may be wrong
USEFUL = 0.75  # how many verdicts must be right. An AI that is never sure makes no mistakes either
ROUNDS = 6


def collect(name: str, jobs: list) -> None:
    """Asks until every reply is there and saved. The limit for each minute makes some of them wait."""
    for number in range(ROUNDS):
        failed, problem = [], ""
        for done, job in enumerate(jobs, 1):
            print(f"\r{name}: {done} of {len(jobs)}  ", end="", flush=True)
            try:
                job()
            except GatewayError as error:
                failed.append(job)
                problem = str(error)
                if any(word in problem for word in ("key", "model", "blocked")):
                    sys.exit(f"\nStopped: {problem}")
        print()
        if not failed:
            return
        print(f"  {len(failed)} have no reply yet: {problem}")
        if number and len(failed) == len(jobs):
            break
        jobs = failed
        time.sleep(60)
    sys.exit("Stopped. This is probably the limit for today. Run the same command again tomorrow: all replies so far are saved.")


def graded(gateway: Gateway, which: str) -> list:
    return [partial(grade, gateway, question, answer) for question, answer, _ in cases(which)]


def main(service: str, number: int) -> None:
    if not SERVICES[service].ready:
        sys.exit(f"This window has no key. Use the one where you entered {SERVICES[service].key_name}.")
    gateway = Gateway(lambda *_: True, [SERVICES[service]], requests=1_000, tell=lambda _: None)
    print(f"Measuring {SERVICES[service].model}. You can leave this window alone, but don't close it.\n")
    collect("Practice answers", graded(gateway, "dev"))
    table = check_grading.with_ai(service, "dev")
    said = sum(n for (_, got), n in table.items() if got == STATED)
    wrong = sum(n for (real, got), n in table.items() if got == STATED != real)
    right = sum(n for (real, got), n in table.items() if got == real)
    if not said or wrong / said > BAR or right / table.total() < USEFUL:
        sys.exit("\nFinished for now. The practice answers show something to repair first, so the test answers were not touched.")
    collect("Test answers", graded(gateway, "test"))
    check_grading.with_ai(service, "test")
    collect("Public answers", [partial(gateway.ask, TASK, check_public.request(row), FORM) for _, row in check_public.sample(number)])
    check_public.main(service, number)
    if (HERE / "human_marks.json").exists():
        collect("Answers marked by you", graded(gateway, "human"))
        check_grading.with_ai(service, "human")
    print("\nFinished.")


if __name__ == "__main__":
    sys.argv.append("yes")
    main(next((a for a in sys.argv[1:] if a in SERVICES), "groq"), 40)
