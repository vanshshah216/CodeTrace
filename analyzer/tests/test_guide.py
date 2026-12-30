"""The explanation of the whole project. Every sentence is compared with the code of a small website."""

import json
import time

import pytest
from site_files import CONFIGS, SITE
from test_open_questions import ORDERS
from test_parts import space
from test_study import write

from codetrace.analyze import open_workspace
from codetrace.guide import Guide, _paragraphs
from codetrace.open_questions import OpenBuilder
from codetrace.questions import build_questions
from codetrace.study import Study

README = """# City Library

[![build](https://example.org/x.svg)](https://example.org)

A website where people of the city can look for books and write to the library.

## Setup

First, install everything that this project needs with the package manager.
"""


def explain(files, configs=None):
    opened = space(files, configs or {})
    builder = OpenBuilder(opened)
    return Guide(Study(builder), build_questions(opened), builder.build()).build()


def explain_folder(folder, files):
    """As the website does it: from a folder, so that the README is read too."""
    opened = open_workspace(write(CONFIGS | files, folder))
    builder = OpenBuilder(opened)
    return Guide(Study(builder), build_questions(opened), builder.build()).build()


def told(guide, section: str) -> list[str]:
    return next((s["text"] for s in guide["story"] if s["id"] == section), [])


@pytest.fixture(scope="module")
def guide():
    return explain(SITE, CONFIGS)


def test_what_the_project_is_in_its_own_words(guide, tmp_path):
    assert guide["about"]["path"] == "app/layout.tsx" and guide["about"]["line"] == 4
    assert guide["about"]["text"] == "City Library: Books for everyone in the city. Ask us at [removed]"  # nobody's address
    readme = explain_folder(tmp_path, SITE | {"README.md": README})["about"]
    assert (readme["text"], readme["path"], readme["line"]) == (
        "A website where people of the city can look for books and write to the library.", "README.md", 5)


def test_a_readme_without_a_description():
    """Instructions, lists and code say nothing about what the project is."""
    text = "# Shop\n\n- fast and simple and easy to use for everybody here\n\n```\nthis is an example of code that is long enough to be a text\n```\n\n"
    assert list(_paragraphs(text + "To install the project you have to run this command in a terminal.\n")) == []
    assert list(_paragraphs(text + "## Deployment\n\nThe project is sent to the server by a machine every evening.\n")) == []


def test_the_story(guide):
    assert [s["id"] for s in guide["story"]] == ["pages", "server", "data", "protection", "outside"]
    assert told(guide, "pages")[0] == "Visitors can open 5 pages. Next.js makes each of them from a file, so the folders decide the addresses."
    assert told(guide, "server") == ["The server answers 1 request: `POST /api/contact`."]
    data = told(guide, "data")
    assert data[0] == "The data is kept in Supabase." and data[1].startswith("It uses 4 tables: `books`")
    assert any("only reading was found" in t for t in data)
    assert told(guide, "outside")[0] == "`nodemailer` connects the project with the mail server, in `route.ts`."
    assert any("only the rules inside the database decide" in t for t in told(guide, "protection"))


def test_a_change_of_data_is_not_overlooked():
    """`books` is changed on one page, so it isn't "only read" any more."""
    page = SITE["app/contact/page.tsx"].replace("event.preventDefault()", "event.preventDefault()\n    await supabase.from('books').insert({ text })")
    changed = explain(SITE | {"app/contact/page.tsx": "import { supabase } from '@/lib/client'\n" + page}, CONFIGS)
    [text] = [t for t in told(changed, "data") if "only reading" in t]
    assert "`books`" not in text and all(f"`{name}`" in text for name in ("staff", "events", "reviews"))
    assert next(s for s in changed["screens"] if s["address"] == "/contact")["changes"] == ["books"]


def test_every_page_and_what_is_behind_it(guide):
    pages = {s["address"]: s for s in guide["screens"]}
    assert set(pages) == {"/", "/books", "/books/:id", "/people", "/contact"}
    assert pages["/books/:id"]["reads"] == ["books", "reviews"] and pages["/"]["reads"] == ["events"]
    assert pages["/contact"]["sends"] == ["route::POST /api/contact"] and not pages["/contact"]["reads"]
    assert "components/menu.tsx::Menu" in pages["/books"]["shows"]


def test_every_file_has_a_place(guide):
    files = [f for part in guide["parts"] for f in part["files"]]
    code = {p for p in SITE if "/ui/" not in p}
    assert code <= {f["path"] for f in files} and len(files) == len({f["path"] for f in files})
    ready = next(p for p in guide["parts"] if p["name"] == "Ready-made parts")
    assert ready["total"] == 4 or ready["total"] == 5
    text = {f["path"]: f["text"] for f in files}
    assert "Nothing was found that uses it" in text["lib/forgotten.ts"]
    assert not [p for p, t in text.items() if "Nothing was found" in t and p != "lib/forgotten.ts"]
    assert text["app/people/page.tsx"].startswith("Shows the page `/people`. Reads `staff` in the database")  # through `store`
    assert text["app/layout.tsx"] == "The frame around every page in its folder."


def test_only_the_names_of_settings(guide):
    assert {s["name"] for s in guide["settings"]} == {"MAIL_USER", "MAIL_PASSWORD", "NEXT_PUBLIC_SUPABASE_URL", "NEXT_PUBLIC_SUPABASE_KEY"}
    assert [c["run"] for c in guide["commands"]] and {c["run"] for c in guide["commands"]} == {"npm run dev", "npm run build"}


def test_one_way_through_a_project_with_a_server():
    guide = explain(ORDERS)
    assert guide["example"]["kind"] == "request" and len(guide["example"]["steps"]) >= 3
    assert all(step["evidence"] and step["text"] for step in guide["example"]["steps"])


def test_a_service_on_the_internet_is_a_step(guide):
    """What the only request is for: it sends a mail."""
    assert guide["example"]["name"] == "POST /api/contact"
    last = guide["example"]["steps"][-1]
    assert last["text"] == "`POST` uses `nodemailer`, which connects it with the mail server."
    assert "createTransport" in last["evidence"][0]["text"]


def test_what_to_read_first(guide):
    """A helper that only the ready-made parts use explains nothing about the project."""
    paths = [f["path"] for f in guide["first"]]
    assert paths[0] == "app/page.tsx" and {"app/api/contact/route.ts", "lib/store.ts"} <= set(paths)
    helper = {"lib/utils.ts": "export function cn(...all) { return all.join(' ') }\n"}
    parts = {p: "import { cn } from '@/lib/utils'\n" + t for p, t in SITE.items() if "/ui/" in p}
    assert "lib/utils.ts" not in [f["path"] for f in explain(SITE | helper | parts, CONFIGS)["first"]]


def test_every_line_that_is_named_exists(guide):
    def places(value):
        if isinstance(value, dict):
            if isinstance(value.get("path"), str) and isinstance(value.get("line"), int):
                yield value["path"], value["line"]
            for inner in value.values():
                yield from places(inner)
        elif isinstance(value, list):
            for inner in value:
                yield from places(inner)

    found = list(places(guide))
    assert len(found) > 20
    for path, line in found:
        assert 1 <= line <= len(SITE[path].split("\n")), (path, line)


def test_no_secret_and_no_address_of_a_person(tmp_path):
    """A key in a command, in the description, or next to a setting must not reach the website."""
    key = "sk-proj-" + "Ab3dEf6hIj9kLm2nOp5qRs8t"
    files = SITE | {"README.md": f"# Library\n\nA website for the books of our city. The key for the service is {key} for everybody.\n",
                    "lib/client.ts": SITE["lib/client.ts"] + f"export const serviceKey = '{key}'\n"}
    configs = CONFIGS | {"package.json": CONFIGS["package.json"].replace('"next dev"', f'"API_KEY={key} next dev --user=anna:pa55word99"')}
    text = json.dumps(explain_folder(tmp_path, files | configs))
    assert "A website for the books of our city." in text and "next dev --user=" in text  # both were read
    assert key not in text and "library@example.org" not in text and "pa55word99" not in text


def test_a_hostile_readme_is_only_text_and_not_slow(tmp_path):
    text = "# X\n\n" + "<script>alert(1)</script> [click](javascript:alert(1)) this is a long sentence with many words. " + "[" * 50_000 + "\n"
    about = explain_folder(tmp_path, SITE | {"README.md": text})["about"]
    assert about["path"] == "README.md" and len(about["text"]) <= 600 and "<" not in about["text"]


@pytest.mark.parametrize("piece", ["[", "![", "](", "<!--", "<a ", "**_", "> ", "```\n", "# about\n", "a_*b ", "title: '", "<title>", "<meta name='description' content='"])
def test_no_text_of_a_project_takes_long(tmp_path, piece):
    text = (piece * 200_000)[:400_000]
    files = {"README.md": text, "index.html": text, "package.json": json.dumps({"description": text, "scripts": {"dev": text}}),
             "app/layout.tsx": f"export const metadata = {{}}\n// {text.replace(chr(10), ' ')}\n", "app/page.tsx": SITE["app/page.tsx"]}
    opened = open_workspace(write(files, tmp_path))
    begin = time.perf_counter()
    Guide(Study(OpenBuilder(opened)), [], []).build()
    assert time.perf_counter() - begin < 3


def test_a_project_without_anything_to_tell():
    guide = explain({"a.py": "def add(a, b):\n    return a + b\n"})
    assert guide["about"] is None and guide["example"] is None and not guide["screens"] and not guide["story"]
