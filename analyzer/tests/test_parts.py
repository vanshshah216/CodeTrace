"""Pages, and the questions about pages, tables, effects, replies, settings and packages. All answers are worked out by hand."""

import pytest
from site_files import CONFIGS, ROUTER, SITE

from codetrace.analyze import read_workspace
from codetrace.discover import ready_made
from codetrace.open_questions import OpenBuilder
from codetrace.questions import Builder, build_questions
from codetrace.study import Study


def space(files=SITE, configs=CONFIGS):
    return read_workspace({path: text.encode() for path, text in files.items()}, configs)


@pytest.fixture(scope="module")
def quiz():
    return build_questions(space())


def one(quiz, kind: str, *words: str):
    """The only question of this kind that holds all words, as (question, right options)."""
    found = [q for q in quiz if q.kind == kind and all(w in q.prompt + q.code for w in words)]
    assert len(found) == 1, [q.prompt for q in quiz if q.kind == kind]
    return found[0], {found[0].options[i] for i in found[0].answer}


# --- pages ----------------------------------------------------------


def test_pages_of_nextjs():
    screens = Builder(space()).screens
    assert {s.address: s.component.split("::")[1] for s in screens.known} == {
        "/": "HomePage", "/books": "BooksPage", "/books/:id": "BookPage", "/people": "PeoplePage", "/contact": "ContactPage"}
    needs = {s.address: {(o.action, o.target) for o, _ in screens.data(s)} for s in screens.known}
    assert needs == {"/": {("read", "events")}, "/books": {("read", "books")}, "/books/:id": {("read", "books"), ("read", "reviews")},
                     "/people": {("read", "staff")}, "/contact": set()}
    assert {s.address: [c.route for c, _ in screens.sends(s)] for s in screens.known if screens.sends(s)} == {"/contact": ["route::POST /api/contact"]}


def test_pages_of_react_router():
    screens = Builder(space(ROUTER, {})).screens
    assert {(s.address, *s.also): s.component.split("::")[1] for s in screens.known} == {
        ("/",): "Home", ("/shop", "/shop/:category"): "Shop", ("/account/orders",): "Account"}
    assert [c.route for s in screens.known if s.address == "/shop" for c, _ in screens.sends(s)] == ["route::GET /api/items"]


def test_ready_made_parts_need_company():
    """One button in a folder `ui` can be the user's own. Four known names together are copied."""
    assert ready_made(["ui/button.tsx", "ui/my-list.tsx"]) == set()
    many = {f"c/ui/{n}.tsx" for n in ("button", "card", "badge")}
    assert ready_made([*many, "c/ui/my-list.tsx", "lib/card.tsx"]) == many


def test_nothing_is_asked_about_ready_made_parts(quiz):
    assert not any("ui/" in path or "Chart" in path for q in quiz for path in q.about)
    assert not any(name in option for q in quiz if q.kind != "package" for option in q.options for name in ("chart.tsx", "`Button`"))


# --- questions ------------------------------------------------------


def test_the_component_of_a_page(quiz):
    question, right = one(quiz, "page", "`/books/42`")
    assert right == {"`BookPage`"} and question.about == ["page: /books/:id", "app/books/[id]/page.tsx::BookPage"]


def test_the_pages_that_use_a_table(quiz):
    question, right = one(quiz, "page data", "`staff`")
    assert right == {"`/people`"} and set(question.options) - right <= {"`/`", "`/books`", "`/books/:id`", "`/contact`"}
    assert one(quiz, "page data", "`events`")[1] == {"`/`"}  # through a component on the page
    assert not [q for q in quiz if q.kind == "page data" and "`books`" in q.prompt]  # `store` holds `getBooks`, so nothing else that uses `store` is certainly wrong


def test_the_page_that_sends_a_request(quiz):
    assert one(quiz, "page request", "`POST /api/contact`")[1] == {"`/contact`"}


def test_the_functions_that_use_a_table(quiz):
    question, right = one(quiz, "table", "`books`")
    assert right == {"`store.getBooks` in store.ts", "`BookPage.load` in [id]/page.tsx"}
    assert set(question.options) - right == {"`store.getStaff` in store.ts", "`store.getEvents` in store.ts"}


def test_who_shows_a_component(quiz):
    assert one(quiz, "component", "`Opening`")[1] == {"`Welcome` in welcome.tsx"}
    menu = one(quiz, "component", "`Menu`")[1]
    assert menu == {"`HomePage` in app/page.tsx", "`BooksPage` in books/page.tsx"}


def test_when_an_effect_runs_again(quiz):
    question, right = one(quiz, "effect", "getBooks")
    assert right == {"`page`", "`search`"} and "[ ? ]" in question.code and "[page, search]" not in question.code
    assert one(quiz, "effect", "document.title")[1] == {"None of these"}
    assert one(quiz, "effect", "load(params.id)")[1] == {"`params`"}
    assert not [q for q in quiz if q.kind == "effect" and "setPage(1)" in q.code]  # `long` is computed from `search`, so both would be right


def test_the_status_of_a_check(quiz):
    assert one(quiz, "reply", "tooFast")[1] == {"429 (too many requests)"}
    assert one(quiz, "reply", "!text")[1] == {"400 (the request is wrong)"}


def test_a_status_that_is_not_certain_is_not_asked():
    route = """from flask import Flask, abort
app = Flask(__name__)
%s
@app.route('/a')
def show():
    if not found:
        abort(404)
    if broken:
        if very:
            abort(500)
        abort(503)
    return 'a'
"""
    def replies(extra):
        return [q.code for q in build_questions(space({"app.py": route % extra}, {})) if q.kind == "reply"]

    assert replies("") == ["if not found:\n    ...", "if very:\n    ..."]  # `if broken` can end in two ways
    assert replies("@app.errorhandler(404)\ndef missing(error):\n    return 'x', 200") == []  # it can turn one status into another


def test_a_missing_setting(quiz):
    question, right = one(quiz, "setting", "`MAIL_PASSWORD`")
    assert right == {"`app/api/contact/route.ts`"} and question.about == ["setting: MAIL_PASSWORD", "setting: MAIL_USER"]
    assert not any("process.env" in option for option in question.options)


def test_a_replaced_package(quiz):
    assert one(quiz, "package", "`nodemailer`")[1] == {"`app/api/contact/route.ts`"}
    assert not [q for q in quiz if q.kind == "package" and ("`@/" in q.prompt or "`./" in q.prompt)]


def test_packages_of_python_are_not_modules_of_the_project():
    files = {"shop/db.py": "import os\nimport requests\nfrom shop import tools\n", "shop/tools.py": "import json\n", "shop/a.py": "x = 1\n",
             "shop/b.py": "y = 1\n", "shop/c.py": "z = 1\n"}
    assert [q.about for q in build_questions(space(files, {})) if q.kind == "package"] == [["package: requests"]]


# --- written questions ----------------------------------------------


def test_a_page_in_writing():
    questions = {q.about[0]: q for q in OpenBuilder(space()).build() if q.kind == "page"}
    assert [f.text for f in questions["page: /books/:id"].facts] == [
        "`BookPage` shows this page.",
        "`BookPage` calls `load`, which can read `books` in the database.",
        "`BookPage` calls `load`, which can read `reviews` in the database."]
    assert [f.kind for f in questions["page: /contact"].facts] == ["handler", "sends"]
    assert [f.text for f in questions["page: /"].facts][1] == "`HomePage` shows `Welcome`, which leads to `getEvents`, which can read `events` in the database."
    assert all(f.evidence for q in questions.values() for f in q.facts)


def test_what_depends_on_a_function_of_a_page():
    changes = {q.about[0]: q for q in OpenBuilder(space()).build() if q.kind == "change"}
    facts = [f.text for f in changes["lib/store.ts::store.getBooks"].facts]
    assert facts == ["`BooksPage` calls it.", "The page `/books` uses it.", "`getBooks` can read `books` in the database."]


def test_design_questions_about_pages():
    study = Study(OpenBuilder(space()))
    prompts = " ".join(q.prompt for q in study.designs())
    assert "reads `books` directly from the database" in prompts or "reads `reviews` directly from the database" in prompts
    assert "`lastByAddress` in route.ts keeps its data in the memory" in prompts
    assert "`POST /api/contact` depends on the mail server" in prompts
    assert "{" not in prompts
    found = [f.text for f in study.findings() if f.kind == "unlimited"]
    assert found == ["`getStaff` seems to read all of `staff` at once."]  # the others have a limit, a range or a filter


def test_the_same_answer_does_not_come_again_and_again():
    """Six packages in one file: which file imports them is asked twice, not six times."""
    names = ("express", "cors", "helmet", "morgan", "multer", "compression")
    files = {"server.js": "".join(f"const {n} = require('{n}');\n" for n in names), **{f"lib/{x}.js": f"exports.{x} = () => 1;\n" for x in "abcdef"}}
    found = [q for q in build_questions(space(files, {})) if q.kind == "package"]
    assert len(found) == 2 and len({q.prompt for q in found}) == 2
