"""Mark answers yourself, without seeing what an AI thinks. Your marks show how good the grading really is.

python eval/mark.py                     mark the answers. You can stop at any time and go on later
python eval/mark.py --build <folder>... look up the questions in these downloaded projects. Needed once
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
QUESTIONS = HERE / "data" / "human_questions.json"  # holds lines of other people's code, so it isn't part of this repository
MARKS = HERE / "human_marks.json"
KEYS = {"s": "stated", "c": "contradicted", "m": "missing", "u": "can't tell"}
HELP = """
You see a question, the proven facts, and an answer that a student could give. For each fact, press one key and Enter:

  s  stated         the answer says this, in any words
  c  contradicted   the answer says something that is false if the fact is true
  m  missing        the answer doesn't mention it
  u  can't tell     it comes close, but you are not sure what is meant

  b  goes back one answer.  q  saves and stops.

Judge only what is written. Example: "the login is checked first" states the fact "`protect` runs before the handler".
Function names are not needed, unless the fact is only about which function it is ("`getOrders` handles the request").
"""


def load(file: Path) -> list | dict:
    return json.loads(file.read_text("utf-8"))


def build(folders: list[str]) -> None:
    from codetrace.analyze import open_workspace
    from codetrace.open_questions import build_open_questions

    found, projects = [], {}
    for number, item in enumerate(load(HERE / "human_answers.json")):
        name = item["project"]
        if name not in projects:
            place = next((Path(f) / name for f in folders if (Path(f) / name).is_dir()), None) or sys.exit(f"{name} is in none of the folders")
            projects[name] = build_open_questions(open_workspace(place))
        fitting = [q for q in projects[name] if item["find"] in q.prompt]
        if len(fitting) != 1:
            sys.exit(f"{name}: {len(fitting)} questions fit {item['find']}")
        found.append({"id": str(number), "project": name, "answer": item["answer"], "question": fitting[0].to_dict()})
    QUESTIONS.parent.mkdir(exist_ok=True)
    QUESTIONS.write_text(json.dumps(found, ensure_ascii=False), "utf-8")
    print(f"{len(found)} answers about {len(projects)} projects, {sum(len(f['question']['facts']) for f in found)} facts to mark.")


def ask(item: dict, title: str) -> list[str] | str:
    question = item["question"]
    print(f"\n\n{'=' * 78}\n{title}   (project {item['project']})\n\n{question['prompt']}\n\n  ANSWER: {item['answer']}\n")
    marks = []
    for number, fact in enumerate(question["facts"], 1):
        while (key := input(f"  {number}. {fact['text']}\n       s, c, m or u? ").strip().lower()) not in (*KEYS, "b", "q"):
            print("       Please type s, c, m or u (or b to go back, q to stop).")
        if key in ("b", "q"):
            return key
        marks.append(KEYS[key])
    return marks


def main() -> None:
    items, marks = load(QUESTIONS), load(MARKS) if MARKS.exists() else {}
    print(HELP)
    place = next((n for n, item in enumerate(items) if item["id"] not in marks), len(items))
    while place < len(items):
        given = ask(items[place], f"Answer {place + 1} of {len(items)}")
        if given == "q":
            break
        if given == "b":
            place = max(0, place - 1)
            continue
        marks[items[place]["id"]] = given
        MARKS.write_text(json.dumps(marks, indent=1), "utf-8")
        place += 1
    left = sum(item["id"] not in marks for item in items)
    print(f"\nSaved. {'All answers are marked. Thank you!' if not left else f'{left} answers are left. Start the program again to go on.'}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--build"]:
        build(sys.argv[2:])
    elif not QUESTIONS.exists():
        sys.exit("The questions are missing. Run it with --build first.")
    else:
        try:
            main()
        except (EOFError, KeyboardInterrupt):
            print("\nStopped. Finished answers are saved.")
