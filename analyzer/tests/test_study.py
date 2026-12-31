"""Technologies, design questions, points to check, and the report for the website."""

import json
import zipfile

import pytest
from test_gateway import answer, make, servers, waits  # noqa: F401 - two of them are fixtures
from test_open_questions import ORDERS

from codetrace.analyze import read_workspace
from codetrace.grade import CONTRADICTED, MISSING, STATED, UNCLEAR, check, follow_up, grade, next_point
from codetrace.ingest import IngestError
from codetrace.isolate import run_limited
from codetrace.open_questions import CHOICES, OpenBuilder
from codetrace.report import build_report, report_of_zip
from codetrace.study import LESSONS, Study


def study(files: dict[str, str]) -> Study:
    return Study(OpenBuilder(read_workspace({path: text.encode() for path, text in files.items()})))


def write(files: dict[str, str], folder):
    for path, text in files.items():
        target = folder / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, "utf-8")
    return folder


def test_every_technology_has_a_complete_lesson():
    assert {name for name, _ in CHOICES.values()} == set(LESSONS)
    for name, lesson in LESSONS.items():
        assert all(lesson[part] for part in ("what", "why", "cost", "instead")), name
        assert lesson["docs"].startswith("https://"), name
        for prompt, *points in lesson["ask"]:
            assert prompt.endswith("?") and len(points) == 3, prompt
            assert all(point.endswith(".") and hint.endswith("?") for point, hint in points), prompt


def test_technologies_show_where_they_are_used():
    found = {t["name"]: t for t in study(ORDERS).technologies()}
    assert "MongoDB with Mongoose" in found and "Express" in found
    assert all("mongoose" in e.text for e in found["MongoDB with Mongoose"]["evidence"])


def test_design_questions_are_about_real_requests():
    prompts = [q.prompt for q in study(ORDERS).designs()]
    assert any("`GET /api/orders`" in p and "one million" in p for p in prompts)
    assert any("`POST /api/users`" in p and "same moment" in p and "`Coupon`" in p for p in prompts)
    assert not any("{" in p for p in prompts)


def test_without_routes_only_general_questions_are_left():
    kinds = [q.kind for q in study({"a.py": "def add(a, b):\n    return a + b\n"}).questions()]
    assert kinds == ["design", "pitch"]


APP = """const express = require('express');
const { Note } = require('./models');
const app = express();
const guard = (req, res, next) => { if (!req.user) return res.end(); next(); };
const list = async (req, res) => { res.json(await Note.find({})); };
const some = async (req, res) => { res.json(await Note.find({}).limit(20)); };
const save = async (req, res) => { res.json(await Note.create(req.body)); };
const registerUser = async (req, res) => { res.json(await Note.create(req.body)); };
app.get('/notes', list);
app.get('/some', some);
app.post('/open', save);
app.post('/people', registerUser);
app.post('/forgot-password', save);
app.post('/auth/google', save);
app.post('/people/:id/avatar', save);
app.post('/closed', guard, save);
"""
MODELS = "const m = require('mongoose');\nexports.Note = m.model('Note', new m.Schema({}));\n"


def test_points_to_check():
    files = {"app.js": APP, "models.js": MODELS, "page.js": "export function load() { return fetch('/gone'); }\n",
             "config.js": "const password = 'hunter2hunter2';\nconst mail = 'someone@example.com';\n"}
    found = study(files).findings()
    texts = {kind: [f.text for f in found if f.kind == kind] for kind in {f.kind for f in found}}
    # Nobody has an account yet when they register, so a missing check is right there.
    assert texts["open"] == [f"`POST {path}` can change `Note`, and no check runs before the handler." for path in ("/open", "/people/:id/avatar")]
    assert texts["unlimited"] == ["`list` seems to read all of `Note` at once."]
    assert "/gone" in texts["unanswered"][0]
    assert len(texts["secret"]) == 1 and texts["untested"]
    assert "hunter2" not in repr(found)


def test_points_are_graded_by_the_quote_only(servers, tmp_path):  # noqa: F811
    question = next(q for q in study(ORDERS).designs() if "one million" in q.prompt)
    text = "I would add an index and show twenty orders per page."
    servers[0].replies = [answer({"facts": [
        {"number": 1, "quote": "", "verdict": "missing"},
        {"number": 2, "quote": "add an index", "verdict": "stated"},
        {"number": 3, "quote": "twenty orders per page", "verdict": "stated"},
        {"number": 4, "quote": "use a cache", "verdict": "stated"},
        {"number": 5, "quote": "show twenty", "verdict": "contradicted"},
    ]})]
    marks = grade(make(tmp_path, servers[0].service()), question, text)
    assert [m.verdict for m in marks] == [MISSING, STATED, STATED, UNCLEAR, UNCLEAR]  # an opinion can't be wrong
    first = next_point(marks, [])
    assert follow_up(first, marks) == "How do you know where the time goes?"


def test_a_lesson_can_be_contradicted():
    question = next(q for q in study({**ORDERS, "auth.js": "const jwt = require('jsonwebtoken');\n"}).lessons() if "signature protect" in q.prompt)
    text = "Nobody can read it because it is encrypted."
    assert check(CONTRADICTED, "it is encrypted", text, question.facts[1], question)[0] == CONTRADICTED
    assert check(STATED, "the signature", text + " the signature", question.facts[2], question)[0] == UNCLEAR  # only words of the question


# --- the report -----------------------------------------------------


def test_the_report_is_complete_and_holds_no_secret(tmp_path):
    report = build_report(write(ORDERS, tmp_path))
    text = json.dumps(report)
    assert "HIDEME" not in text and "[removed]" in text
    route = next(r for r in report["overview"]["routes"] if r["id"].startswith("route::POST /api/orders"))
    assert route["handler"] == "server/orderController.js::create"
    assert route["guards"] and route["senders"] and {d["target"] for d in route["data"]} == {"Order", "Coupon"}
    file = next(f for f in report["files"] if f["path"] == "server/stock.js")
    take = next(s for s in file["symbols"] if s["name"] == "takeStock")
    assert take["data"][0]["target"] == "Coupon"
    assert [u["id"] for u in take["used_by"]] == ["server/orderController.js::create"]
    assert {q["kind"] for q in report["open"]} == {"request", "change", "choice", "technology", "design", "pitch", "idea"}
    assert len({q["id"] for q in report["open"]}) == len(report["open"])


def test_the_report_has_no_characters_that_a_database_refuses(tmp_path):
    write({"a.py": "def f():\n    return 'a\x00b\u202e'\n"}, tmp_path)
    assert "a b" not in (text := build_report(tmp_path)["files"][0]["text"]) and "'ab'" in text


def test_a_zip_with_one_folder_is_opened_up(tmp_path):
    with zipfile.ZipFile(tmp_path / "p.zip", "w") as bundle:
        for path, text in ORDERS.items():
            bundle.writestr(f"shop-main/{path}", text)
    report = run_limited(report_of_zip, str(tmp_path / "p.zip"))
    assert "server/stock.js" in {f["path"] for f in report["files"]}


def test_a_broken_zip_gives_a_clear_message(tmp_path):
    (tmp_path / "p.zip").write_bytes(b"PK nothing")
    with pytest.raises(IngestError, match="not a valid ZIP"):
        run_limited(report_of_zip, str(tmp_path / "p.zip"))
