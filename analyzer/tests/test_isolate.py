import json
import os
import time

import pytest

from codetrace.cli import main
from codetrace.ingest import IngestError
from codetrace.isolate import run_limited

APP = """
from flask import Flask
app = Flask(__name__)
@app.get("/users\x1b]0;owned\x07\u202e")
def users():
    return load()
def load():
    return %s
@app.get("/a")
def a():
    return 1
@app.get("/b")
def b():
    return 2
"""


def double(number):
    return {"double": number * 2}


def fill_memory():
    kept = []
    while True:
        kept.append(bytearray(10_000_000))
        time.sleep(0.01)


def fail(secret):
    raise KeyError(secret)


def refuse():
    raise IngestError("Too odd.")


def test_returns_the_result():
    assert run_limited(double, 21) == {"double": 42}


def test_stops_work_that_takes_too_long():
    started = time.monotonic()
    with pytest.raises(IngestError, match="Stopped after 1 seconds"):
        run_limited(time.sleep, 60, seconds=1)
    assert time.monotonic() - started < 10


def test_stops_work_that_takes_too_much_memory():
    with pytest.raises(IngestError, match="memory"):
        run_limited(fill_memory, seconds=60, megabytes=300)


def test_survives_a_crash():
    with pytest.raises(IngestError, match="stopped unexpectedly"):
        run_limited(os._exit, 3)


def test_errors_do_not_show_text_from_the_project():
    with pytest.raises(IngestError, match=r"KeyError in test_isolate\.py, line \d+") as caught:
        run_limited(fail, "PASSWORD=123")
    assert "123" not in str(caught.value)
    with pytest.raises(IngestError, match=r"^Too odd\.$"):
        run_limited(refuse)


def test_the_commands_survive_hostile_code(tmp_path, capsys):
    (tmp_path / "app.py").write_text(APP % ("(" * 3000 + "1" + ")" * 3000), "utf-8")
    (tmp_path / "broken.js").write_text("function f(", "utf-8")
    (tmp_path / "tsconfig.json").write_text('{"a":' + "[" * 200_000, "utf-8")
    out = tmp_path / "out.json"
    assert main([str(tmp_path), "--json", str(out)]) == 0
    assert main(["quiz", str(tmp_path), "--answers"]) == 0
    printed = capsys.readouterr().out
    assert "/users" in printed and not set("\x1b\x07\u202e") & set(printed)
    assert {f["path"] for f in json.loads(out.read_text("utf-8"))["files"]} == {"app.py", "broken.js"}
