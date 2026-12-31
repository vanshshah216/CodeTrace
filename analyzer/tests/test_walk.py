"""Each line of code in plain words. The sentences are compared with what the code does."""

import time

import pytest

from codetrace.analyze import read_workspace
from codetrace.learn import IDEAS, walks


def said(path, code, **others):
    """Line -> sentence."""
    files = {path: code.encode()} | {p.replace("__", "/").replace("_js", ".js").replace("_py", ".py"): c.encode() for p, c in others.items()}
    steps, _ = walks(read_workspace(files))
    lines = code.count("\n") + 1
    assert all(1 <= s["line"] <= lines and s["text"] and s["text"].endswith((".", ":")) for s in steps[path]), steps[path]
    return {s["line"]: s["text"] for s in steps[path]}


def test_a_request_from_top_to_bottom():
    found = said("server.js", """const express = require("express");
const { Order } = require("./models");
const app = express();
app.use("/api", limit, express.json());
app.post("/orders", async (req, res, next) => {
  const { items } = req.body;
  if (!items) return res.status(400).json({ error: "empty" });
  try {
    const order = await Order.create({ items });
    res.status(201).json(order);
  } catch (error) {
    next(error);
  }
});
app.listen(3000);
""", models_js='const mongoose = require("mongoose");\nconst Order = mongoose.model("Order", new mongoose.Schema({}));\nmodule.exports = { Order };\n')
    assert found == {
        1: "Gets `express` from `express`.",
        2: "Gets `Order` from the project's own file `models.js`.",
        3: "Creates the server and keeps the answer as `app`.",
        4: 'Requests that begin with `"/api"` go through `limit` and `express.json()`.',
        5: "When `POST /orders` arrives, the function here answers.",
        6: "Takes `items` out of `req.body`.",
        7: "Only if `!items`. Answers the browser with status 400 (the request is wrong).",
        8: "Tries the part below. If something in it fails, the program doesn't stop, but goes on where the error is caught.",
        9: "Saves to `Order` in the database, waits for the answer and keeps it as `order`.",
        10: "Answers the browser with status 201 (created).",
        11: "Runs only if something above failed.",
        12: "Passes the error on.",
        15: "Starts the server, which now waits for requests.",
    }


def test_a_react_component():
    found = said("Shop.jsx", """"use client";
import { useEffect, useState } from "react";
export default function Shop({ id }) {
  const [books, setBooks] = useState([]);
  const router = useRouter();
  useEffect(() => {
    fetch("/api/books").then((r) => r.json()).then(setBooks);
    return () => stop();
  }, [id]);
  if (!books.length) return null;
  return (
    <form onSubmit={(e) => save(e)}>
      {books.map((book) => <Card key={book.id} />)}
      {open && <Dialog />}
      <button onClick={() => setBooks([])}>Clear</button>
    </form>
  );
}
""")
    assert found[1].startswith("This file also runs in the browser")
    assert found[3] == "The component `Shop`. It is given `id`."
    assert found[4] == "The component remembers `books`, which starts as an empty list. `setBooks` changes it and draws the component again."
    assert found[5] == "Gets `router`, which can lead to another page."
    assert found[6] == "Runs the code below after the first drawing, and again whenever `id` changes."
    assert found[7] == "Sends `GET /api/books` to the server, and goes on with the code inside when the answer is there."
    assert found[8].startswith("Gives back a function that cleans up.")
    assert found[10] == "Only if `!books.length`. Gives back `null`."
    assert found[11] == "Draws this on the screen, with the help of `Card` and `Dialog`."
    assert found[12] == "Sending the form runs `save(e)`."
    assert found[13] == "Repeats the part below for each entry of `books`."
    assert found[14] == "The part below is only shown if `open`."
    assert found[15] == "A click runs `setBooks([])`. It changes what the component remembers."


def test_python():
    found = said("app.py", """from fastapi import FastAPI, HTTPException
import json, os
app = FastAPI()
@app.get("/items/{id}")
async def item(id: int, q: str = ""):
    found = [i for i in ITEMS if i.id == id]
    if not found:
        raise HTTPException(status_code=404)
    elif q == "x":
        total = total + 1
    else:
        pass
    for entry in found:
        entry.count += 1
    with open("a.txt") as handle:
        text = handle.read()
    assert text, "empty"
    return {"item": found[0]}
class Shelf(Base):
    name: str
    def __init__(self, name):
        self.name = name
""")
    assert found[2] == "Gets the modules `json` and `os`."
    assert found[4] == "The function below answers `GET /items/{id}`."
    assert found[5] == "The function `item`. It is given `id` and `q`."
    assert found[6] == "Goes through `ITEMS` and collects a value for each entry that fits. Keeps the answer as `found`."
    assert found[7] == "Only if `not found`:"
    assert found[8] == "Answers the browser with status 404 (not found)."
    assert found[9] == 'Otherwise, if `q == "x"`:'
    assert found[11] == "Otherwise:"
    assert found[13] == "Repeats the part below for each `entry` in `found`."
    assert found[14] == "Adds `1` to `entry.count`."
    assert found[15] == 'Uses `open("a.txt") as handle`, and cleans up afterwards in any case.'
    assert found[17] == "Checks that `text`. If not, it stops here with an error."
    assert found[18] == "Sends the answer to the browser."
    assert found[19] == "The class `Shelf`. It builds on `Base`."
    assert found[20] == "There is a field `name`, of the type `str`."
    assert found[21] == "Runs when a new object is created. It is given `name`."
    assert found[22] == "Sets `self.name` to `name`."


def test_java():
    found = said("src/main/java/a/ItemController.java", """package a;
@RestController
@RequestMapping("/api/items")
public class ItemController {
  private final ItemRepository items;
  public ItemController(ItemRepository items) { this.items = items; }
  @GetMapping("/{id}")
  public ResponseEntity<Item> one(@PathVariable Long id) {
    Item item = items.findById(id).orElseThrow();
    for (Tag tag : item.getTags()) {
      tag.load();
    }
    return ResponseEntity.ok(item);
  }
}
""")
    assert found[2] == "This class answers requests. What its methods give back is sent as JSON."
    assert found[3] == 'All addresses in here begin like this: `@RequestMapping("/api/items")`.'
    assert found[5] == "Each object has `items`, of the type `ItemRepository`."
    assert found[6].startswith("Runs when a new object is created. It is given `items`.")
    assert found[7] == "The method below answers `GET /api/items/{id}`."
    assert found[8] == "The function `one`. It is given `id`."
    assert found[10] == "Repeats the part below for each `tag` in `item.getTags()`."
    assert found[13] == "Answers the browser with status 200 (it worked)."


@pytest.mark.parametrize("code, wrong", [
    ("function reducer(state, action) {\n  return { loading: false };\n}\n", "browser"),  # just an object
    ("async function load() {\n  const response = await fetch(url);\n  return response.json();\n}\n", "Sends the answer"),  # reads an answer
    ("function f(res) {\n  return res.status === 200;\n}\n", "browser"),
    ("const all = ids.map((id) => id);\nhistory.push('/x');\nconst p = path.join(a, b);\n", "entry to the end"),
    ("const p = path.join(a, b);\n", "one text"),
    ("SwiperCore.use([Navigation]);\npassport.use(new Local(check));\n", "request"),
    ("ReactDOM.render(<App />, box);\ncreateRoot(box).render(<App />);\n", "Fills"),
])
def test_nothing_is_said_that_is_not_so(code, wrong):
    assert wrong not in " ".join(said("a.js", code).values())


def test_loops_and_local_addresses():
    found = said("a.js", """import axios from "axios";
for (const a of b) go(a);
for (const key in b) go(key);
for (let i = 0; i < 9; i++) go(i);
axios.delete(`http://localhost:5000/posts/${id}`);
""")
    assert found[2].startswith("Repeats the part below for each `a` of `b`.")
    assert found[3].startswith("Repeats the part below for each name of a field in `b`, here called `key`.")
    assert found[4].startswith("Repeats the part below as long as `i < 9`.")
    assert found[5] == "Sends `DELETE /posts/{}` to the server."


def test_what_draws_a_page():
    assert said("index.jsx", "ReactDOM.render(<App />, box);\n")[1] == "Draws this on the page."
    assert "Fills an HTML page" in said("views.py", "from django.shortcuts import render\ndef home(request):\n    return render(request, 'home.html')\n")[3]


def test_a_query_that_is_only_prepared():
    found = said("db.py", "from sqlalchemy import select\nfrom .models import Item\ndef all(session):\n    query = select(Item)\n    return session.scalars(query).all()\n",
                 models_py="class Item(Base):\n    __tablename__ = 'items'\n")
    assert "Reads `Item`" not in found[4]


def test_secrets_are_not_repeated():
    key = "sk_live_" + "4eC39HqLyjWDarjtT1zdp7dc"
    code = f'const stripe = new Stripe("{key}");\nconst password = "hunter2secret!";\nconnect({{ url: "postgres://admin:Tr0ub4dor@db/shop" }});\nsave("{key}");\nif (key === "{key}") go();\nitems.map(() => "{key}");\n'
    text = " ".join(said("a.js", code).values())
    assert key not in text and "hunter2" not in text and "Tr0ub4dor" not in text


def test_code_in_quotes_can_not_break_out():
    found = said("a.js", "const a = b.c[`x` + '` <script>alert(1)</script> `'];\nif (x === `\n` + '`') y();\n")
    assert all(text.count("`") % 2 == 0 for text in found.values()), found


@pytest.mark.parametrize("name, code", {
    "blocks inside blocks": ("a.js", "if (a) {\n" * 5000 + "}" * 5000),
    "endless else if": ("a.js", "if (a) b();\n" + "else if (a) b();\n" * 5000),
    "endless elif": ("a.py", "if a:\n    b()\n" + "elif a:\n    b()\n" * 5000),
    "awaits": ("a.js", "async function f() { x = " + "await " * 20_000 + "y; }"),
    "assignments": ("a.js", "a = " * 20_000 + "1;"),
    "chain": ("a.js", "a" + ".then(b)" * 8000 + ";"),
    "functions inside functions": ("a.js", "f(() => " * 5000 + "1" + ")" * 5000),
    "brackets": ("a.py", "x = " + "(" * 20_000 + "1" + ")" * 20_000),
    "components": ("a.jsx", "const A = () => " + "<div>{a && " * 3000 + "1" + "}</div>" * 3000),
    "expect": ("a.js", "expect(a)" + ".not" * 20_000 + ".toBe(1);"),
    "many lines": ("a.js", "call(a, b);\n" * 60_000),
}.items())
def test_hostile_code_is_no_problem(name, code):
    started = time.monotonic()
    steps, _ = walks(read_workspace({code[0]: code[1].encode()}))
    assert time.monotonic() - started < 20
    assert all(len(s) <= 1501 for s in steps.values())


def test_every_idea_of_the_walk_has_a_lesson():
    import re
    from pathlib import Path

    import codetrace.walk
    source = Path(codetrace.walk.__file__).read_text("utf-8")
    named = set(re.findall(r'ideas=\["([\w-]+)"', source)) | set(codetrace.walk.IDEAS.values()) | set(codetrace.walk.HOOK_IDEAS.values()) | set(codetrace.walk.ANNOTATION_IDEAS.values())
    assert named and named <= set(IDEAS)
