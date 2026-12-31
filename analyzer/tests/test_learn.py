"""The lessons, and what the project has to do with them."""

import json
import re

import pytest
from site_files import CONFIGS, SITE
from test_open_questions import ORDERS
from test_study import write

from codetrace.analyze import open_workspace
from codetrace.learn import IDEAS, LESSONS, SIGNS, WALKED
from codetrace.report import build_report


@pytest.fixture
def learned(tmp_path):
    def run(files):
        folder = write(files, tmp_path)
        report = build_report(folder)
        report["ideas"] = {i["id"]: i for i in report["overview"]["learn"]["ideas"]}
        report["design"] = report["overview"]["learn"]["design"]
        space = open_workspace(folder)
        for place in [e for i in report["ideas"].values() for e in i["evidence"]] + [e for p in (*report["design"]["parts"], *report["design"]["tight"]) for e in p["evidence"]]:
            assert 1 <= place["line"] <= len(space.lines(place["path"])), place
        return report
    return run


# --- the lessons themselves ---


def test_every_lesson_is_complete():
    groups = {g[0] for g in LESSONS["groups"]}
    assert len(IDEAS) == len(LESSONS["ideas"]) >= 50
    for lesson in LESSONS["ideas"]:
        assert lesson["group"] in groups
        assert re.fullmatch(r"[a-z-]+", lesson["id"])
        assert len(lesson["gist"]) < 200
        assert lesson["text"] and len(lesson["steps"]) >= 3 and lesson["cost"] and lesson["mistakes"] and lesson["when"] and lesson["words"]
        assert lesson["docs"][1].startswith("https://")
        for question, *points in lesson["ask"]:
            assert question.endswith((".", "?")) and len(points) == 3
            assert all(point.endswith(".") and hint.endswith("?") for point, hint in points)
        assert json.dumps(lesson).count("`") % 2 == 0, lesson["id"]


def test_no_word_is_explained_twice_and_no_question_asked_twice():
    words = [w.lower() for lesson in LESSONS["ideas"] for w in lesson["words"]]
    asked = [q[0] for lesson in LESSONS["ideas"] for q in lesson["ask"]]
    assert len(set(words)) == len(words) and len(set(asked)) == len(asked)


def test_everything_that_is_looked_for_has_a_lesson():
    assert set(WALKED) | set(SIGNS) <= set(IDEAS)


# --- what the project has to do with them ---


def test_a_shop(learned):
    report = learned(ORDERS)
    ideas = report["ideas"]
    assert {n for n, i in ideas.items() if i["state"] == "found"} >= {"modules", "async", "http", "rest", "models", "orm"}
    assert ideas["tests"]["state"] == ideas["release"]["state"] == "next"
    assert list(ideas) == [n for n in IDEAS if n in ideas]  # in the order in which one learns them
    questions = [q for q in report["open"] if q["kind"] == "idea"]
    assert questions and {q["about"][0] for q in questions} <= {f"Idea: {IDEAS[n]['title']}" for n in ideas}


def test_a_website(learned):
    report = learned(CONFIGS | SITE)
    assert report["ideas"]["routing"]["state"] == "found"
    assert report["design"]["parts"][0]["name"] == "The browser"
    assert all(p["fails"] and p["grows"] and p["idea"] in IDEAS for p in report["design"]["parts"])


LOOP = {
    "models.js": 'const mongoose = require("mongoose");\nconst User = mongoose.model("User", new mongoose.Schema({ name: { type: String } }));\nconst Order = mongoose.model("Order", new mongoose.Schema({}));\nmodule.exports = { User, Order };\n',
    "index.js": """const express = require("express");
const { User, Order } = require("./models");
const app = express();
app.get("/orders", async (req, res) => {
  const orders = await Order.find({ open: true });
  for (const order of orders) {
    order.user = await User.findById(order.userId);
  }
  res.json(orders);
});
app.post("/orders", async (req, res) => {
  await Order.create(req.body);
  await User.updateOne({ _id: 1 }, {});
  res.json({});
});
""",
}


def test_a_query_inside_a_loop(learned):
    report = learned(LOOP)
    tight = [t for t in report["design"]["tight"] if t["idea"] == "loops"]
    assert [e["line"] for e in tight[0]["evidence"]] == [6, 7]
    assert report["ideas"]["loops"]["state"] == "found"


def test_what_a_click_does_later_is_no_loop(learned):
    code = """import { useState } from "react";
export function List({ rows }) {
  return rows.map((row) => <button onClick={async () => { await supabase.from("rows").delete().eq("id", row.id); }}>x</button>);
}
"""
    assert "loops" not in learned({"package.json": '{"dependencies": {"react": "1"}}', "List.jsx": code})["ideas"]


def test_two_writes_without_a_transaction(learned):
    idea = learned(LOOP)["ideas"]["transactions"]
    assert idea["state"] == "next" and "`Order` and `User`" in idea["text"][0]
    joined = LOOP | {"index.js": LOOP["index.js"].replace("  await Order.create", "  const session = await mongoose.startSession();\n  await Order.create")}
    assert learned(joined)["ideas"]["transactions"]["state"] == "found"


def test_which_requests_read_and_change_a_thing(learned):
    things = {t["name"]: t for t in learned(LOOP)["design"]["things"]}
    assert things["Order"] == {"name": "Order", "read": [{"kind": "request", "name": "GET /orders"}], "changed": [{"kind": "request", "name": "POST /orders"}]}


def test_scripts_are_the_last_choice_as_an_example(learned):
    seed = 'const { Order } = require("./models");\nOrder.deleteMany();\nOrder.create({});\n'
    database = next(p for p in learned(LOOP | {"aseeder.js": seed})["design"]["parts"] if p["id"] == "database")
    assert database["evidence"][0]["path"] == "index.js"


def test_an_invented_answer_in_a_test_is_no_query(learned):
    java = """import org.springframework.data.jpa.repository.JpaRepository;
interface UserRepository extends JpaRepository<User, Long> {}
class UserServiceTest {
  UserRepository users;
  void reads() {
    when(users.findById(1L)).thenReturn(null);
    users.findById(1L);
  }
}
"""
    steps = {s["line"]: s["text"] for f in learned({"src/test/UserServiceTest.java": java})["files"] for s in f["steps"]}
    assert "database" not in steps.get(6, "")
    assert "Reads `User` from the database" in steps[7]


def test_a_database_is_shown_even_if_its_queries_are_not_understood(learned):
    code = 'import express from "express";\nimport { eq } from "drizzle-orm";\nimport { db, notes } from "./db";\nconst app = express();\n'
    code += 'app.get("/notes", async (req, res) => { res.json(await db.select().from(notes).where(eq(notes.id, 1))); });\n'
    report = learned({"index.ts": code, "db.ts": "export const db = null as any;\nexport const notes = null as any;\n"})
    database = next(p for p in report["design"]["parts"] if p["id"] == "database")
    assert database["name"] == "The database (Drizzle)"
    assert "wasn't recognised" in database["text"]
    assert database["evidence"][0]["line"] == 2


def test_only_what_visitors_wait_for_is_a_bottleneck(learned):
    once = 'const { User } = require("./models");\nasync function fill() {\n  const all = await User.find();\n  return all;\n}\nmodule.exports = { fill };\n'
    tight = learned(LOOP | {"fill.js": once})["design"]["tight"]
    assert not any("fill" in t["text"] for t in tight)
    assert any(t["title"] == "A query inside a loop" for t in tight)


def test_files_that_release_the_project(learned):
    idea = learned(ORDERS | {"Dockerfile": "FROM node", ".github/workflows/test.yml": "on: push", ".env": "KEY=hunter2secret"})
    assert idea["ideas"]["release"]["state"] == "found"
    assert "`Dockerfile`" in idea["ideas"]["release"]["text"][0] and ".env" not in idea["ideas"]["release"]["text"][0]
    assert "hunter2secret" not in json.dumps(idea)


def test_comments_are_no_proof(learned):
    ideas = learned({"a.js": "// use rateLimit, new WebSocket(url) and $transaction( here\nconst a = 1;\nfoo(a);\n"})["ideas"]
    assert not {"limits", "realtime", "transactions"} & {n for n, i in ideas.items() if i["state"] == "found"}


def test_an_empty_project_and_a_strange_one(learned):
    assert learned({"a.txt": "x"})["design"]["parts"] == []
    assert learned({"a.js": "for (;;) for (;;) x.map((a) => y.find((b) => a));\n"})["ideas"]["complexity"]["state"] == "found"


def test_each_file_brings_its_sentences(learned):
    report = learned(LOOP)
    steps = {f["path"]: f["steps"] for f in report["files"]}
    assert any("Repeats the part below" in s["text"] for s in steps["index.js"])
    assert {i for s in steps["index.js"] for i in s["ideas"]} <= set(IDEAS)
