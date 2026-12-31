"""Attack the analyzer with hostile and damaged input. Usage: attack.py <folder with projects> [seconds]

Run it after every milestone. It prints one line per attack and exits with 1 if any of them got through.
Known tricks (unsafe ZIP paths, bad links, crashes, memory) are in the tests. This adds what is slow or random.
"""

import io
import json
import random
import sys
import tempfile
import time
import traceback
import zipfile
from collections import Counter
from pathlib import Path

from codetrace.analyze import Workspace, open_workspace, read_workspace
from codetrace.cli import read_questions
from codetrace.flows import build_flows
from codetrace.ingest import IngestError, open_project
from codetrace.interview import read_open_questions
from codetrace.isolate import run_limited
from codetrace.languages import extract
from codetrace.learn import walks
from codetrace.report import report_on

SIGNS = b"(){}[]<>,;:=.'\"`@\n \\/*\x00\xff"
SERVER = "const app = require('express')();\nfunction h(q, r) {}\napp.get('/a', h);\n"
# Code that a person would never write, made to keep a program busy for hours.
HEAVY = {
    "values inside values": SERVER + "x = {\n" + "a: (\n" * 60_000,
    "unfinished assignments": SERVER + "function go() {\n" + "a = (\n" * 60_000,
    "endless save hooks": SERVER + 's.pre("save", (\n' * 40_000,
    "deep brackets": SERVER + "x = " + "[" * 400_000,
    "blocks inside blocks": SERVER + "if (a) {\n" * 40_000 + "b();" + "}\n" * 40_000,
    "functions inside functions": SERVER + "f(() => {\n" * 30_000 + "})\n" * 30_000,
}


def damage(data: bytes, rng: random.Random) -> bytes:
    """Cut, repeat or overwrite a few random places."""
    for _ in range(rng.randint(1, 5)):
        start = rng.randrange(len(data) + 1)
        end = min(len(data), start + rng.choice([1, 2, 5, 30, 200]))
        noise = bytes(rng.choice(SIGNS) for _ in range(rng.randint(1, 3)))
        data = rng.choice([data[:start] + data[end:], data[:start], data[:end] + data[start:], data[:start] + noise + data[end:]]) or b"x"
    return data


def bug(error: Exception) -> str:
    place = traceback.extract_tb(error.__traceback__)[-1]
    return f"{type(error).__name__} in {Path(place.filename).name}, line {place.lineno}"


def damaged_files(spaces: list[Workspace], seconds: float, rng: random.Random) -> tuple[int, Counter]:
    """Thousands of damaged files, each read alone and told in plain words."""
    files = [(path, source) for space in spaces for path, source in space.sources.items() if 200 < len(source) < 20_000]
    crashes, tried, end = Counter(), 0, time.monotonic() + seconds
    while time.monotonic() < end:
        path, source = rng.choice(files)
        tried += 1
        try:
            broken = damage(source, rng)
            extract(path, broken)
            told, _ = walks(read_workspace({path: broken}))
            if any(not 1 <= step["line"] <= broken.count(b"\n") + 1 for step in told.get(path, [])):
                crashes["a sentence about a line that does not exist"] += 1
        except Exception as error:  # noqa: BLE001
            crashes[bug(error)] += 1
    return tried, crashes


def damaged_projects(spaces: list[Workspace], seconds: float, rng: random.Random) -> tuple[int, Counter]:
    """Fewer, because each one also makes the map, the flows, the questions and the explanation."""
    small = [s for s in spaces if sum(map(len, s.sources.values())) < 60_000]
    crashes, tried, end = Counter(), 0, time.monotonic() + seconds
    while small and time.monotonic() < end:
        space = rng.choice(small)
        path = rng.choice(sorted(space.sources))
        tried += 1
        texts = [{p: damage(t.encode(), rng).decode("utf-8", "replace") if rng.random() < 0.3 else t for p, t in found.items()} for found in (space.configs, space.notes)]
        try:
            changed = read_workspace({**space.sources, path: damage(space.sources[path], rng)}, texts[0])
            changed.notes = texts[1]
            build_flows(changed.project)
            json.dumps(report_on(changed, 0))  # with the map, all questions and the explanation
        except Exception as error:  # noqa: BLE001
            crashes[bug(error)] += 1
    return tried, crashes


def damaged_zips(seconds: float, rng: random.Random) -> tuple[int, Counter]:
    raw = io.BytesIO()
    with zipfile.ZipFile(raw, "w", zipfile.ZIP_DEFLATED) as bundle:
        for number in range(6):
            bundle.writestr(f"src/é{number}/f{number}.py", bytes(rng.randrange(97, 110) for _ in range(300)))
    crashes, tried, end = Counter(), 0, time.monotonic() + seconds
    with tempfile.TemporaryDirectory() as folder:
        archive = Path(folder, "a.zip")
        while time.monotonic() < end:
            data = bytearray(raw.getvalue())
            for _ in range(rng.randint(1, 5)):  # mostly in the directory at the end, which steers the unpacking
                data[rng.randrange(len(data) - 600 if rng.random() < 0.6 else 0, len(data))] = rng.randrange(256)
            archive.write_bytes(data)
            tried += 1
            try:
                with open_project(str(archive)):
                    pass
            except IngestError:
                pass
            except Exception as error:  # noqa: BLE001
                crashes[bug(error)] += 1
            if [p.name for p in Path(folder).iterdir()] != ["a.zip"]:
                crashes["a file landed outside the project"] += 1
    return tried, crashes


def read_plain_words(folder: str) -> int:
    return sum(map(len, walks(open_workspace(folder))[0].values()))


def heavy_code() -> tuple[int, Counter]:
    slow = Counter()
    for name, code in HEAVY.items():
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "a.js").write_text(code, "utf-8")
            for work in (read_questions, read_open_questions, read_plain_words):
                started = time.monotonic()
                try:
                    run_limited(work, folder, seconds=5)
                except IngestError as error:
                    if not str(error).startswith("Stopped after"):
                        slow[f"{name}: {error}"] += 1
                if time.monotonic() - started > 15:
                    slow[f"{name}: not stopped in time"] += 1
    return 3 * len(HEAVY), slow


if __name__ == "__main__":
    seconds, rng = float(sys.argv[2]) if len(sys.argv) > 2 else 15, random.Random()
    spaces = [s for s in map(open_workspace, sorted(p for p in Path(sys.argv[1]).iterdir() if p.is_dir())) if s.sources]
    if not spaces:
        sys.exit("There are no projects in this folder.")
    failed = False
    for name, (tried, problems) in {
        "Damaged files": damaged_files(spaces, seconds, rng),
        "Damaged projects": damaged_projects(spaces, seconds, rng),
        "Damaged ZIP files": damaged_zips(seconds, rng),
        "Code made to run forever": heavy_code(),
    }.items():
        failed |= bool(problems)
        print(f"{name:<25} {tried:>5} tried, {sum(problems.values())} got through")
        for problem, count in problems.most_common(10):
            print(f"    {count} x {problem}")
    sys.exit(failed)
