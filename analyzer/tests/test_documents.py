"""What a project says about itself. All of it comes from strangers."""

import io
import time
import zipfile

from codetrace.documents import kind_of, of_slides, of_text, read_documents
from codetrace.report import build_report

README = """# Leaf Shop

[![build](https://x.example/badge.svg)](https://x.example)

A small **shop** for plants. See [the site](https://shop.example).

## Problem Statement
Plants die because people *forget* to water them.

## Features
- Sign up with `User`
- Order plants
  1. choose
<!-- secret
plan -->

## Challenges faced
The stock got wrong when two people bought at once.

```js
// ## Future: not a heading
```
## Future Scope
* A mobile app
"""


def packed(files: dict[str, str]) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as bundle:
        for name, text in files.items():
            bundle.writestr(name, text)
    return out.getvalue()


def slide(*texts: str) -> str:
    return "<p:sld>" + "".join(f'<a:p><a:r><a:rPr lang="en"/><a:t>{t}</a:t></a:r></a:p>' for t in texts) + "</p:sld>"


def test_a_readme_is_divided_by_its_headings():
    sections = {s.kind: s for s in of_text(README) if s.text}
    assert sections["about"].text == ["A small shop for plants. See the site."]
    assert sections["problem"].text == ["Plants die because people forget to water them."]
    assert sections["features"].text == ["Sign up with `User`", "Order plants"]  # `choose` alone is too short to say anything
    assert sections["challenges"].text == ["The stock got wrong when two people bought at once."]
    assert sections["future"].text == ["A mobile app"]
    assert README.splitlines()[sections["future"].line - 1] == "## Future Scope"  # lines stay right after a comment


def test_headings():
    expected = {"Why this app?": "problem", "Known Issues": "limits", "Installation": "setup", "Tech Stack": "technologies", "To-Do": "future", "Kapitel": "other",
                "Project Objectives": "goal", "Problems we faced": "challenges", "System Architecture": "architecture", "Model accuracy": "results"}
    assert {title: kind_of(title) for title in expected} == expected


def test_slides_and_word():
    slides = packed({"ppt/slides/slide2.xml": slide("Limitations", "Only one language"), "ppt/slides/slide10.xml": slide("Thank you"),
                     "ppt/slides/slide1.xml": slide("Leaf Shop &amp; more", "By a team", "")})
    word = packed({"word/document.xml": '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Objective</w:t></w:r></w:p>'
                                        '<w:p><w:r><w:t xml:space="preserve">Help people </w:t></w:r><w:r><w:t>keep plants</w:t></w:r></w:p>'})
    found = {d["path"]: d for d in read_documents({}, {"talk.pptx": slides, "docs/report.docx": word})}
    assert [(s["title"], s["kind"], s["line"], s["text"]) for s in found["talk.pptx"]["sections"]] == [
        ("Leaf Shop & more", "other", 1, ["By a team"]), ("Limitations", "limits", 2, ["Only one language"])]
    assert [(s["title"], s["text"]) for s in found["docs/report.docx"]["sections"]] == [("Objective", ["Help people keep plants"])]


def test_broken_and_hostile_files_give_nothing():
    bomb = packed({"ppt/slides/slide1.xml": "<a:p><a:t>" + "x" * 9_000_000 + "</a:t></a:p>"})
    entities = packed({"ppt/slides/slide1.xml": '<!DOCTYPE x [<!ENTITY a SYSTEM "file:///etc/passwd">]>' + slide("Title", "&a; stays text")})
    assert read_documents({}, {"a.pptx": b"no zip", "b.docx": b"PK\x03\x04broken", "c.pptx": bomb}) == []
    assert [s.text for s in of_slides(entities)] == [["&a; stays text"]]


def test_no_text_keeps_the_patterns_busy():
    for nasty in ("[" * 900_000, "<!--" * 200_000, "# " + " a" * 400_000, "#" + " " * 900_000 + "x", "<" * 900_000, "*" * 900_000, "|" * 900_000, "\n- " * 300_000):
        started = time.perf_counter()
        read_documents({"README.md": nasty}, {})
        assert time.perf_counter() - started < 3, nasty[:5]
    started = time.perf_counter()
    list(of_slides(packed({"ppt/slides/slide1.xml": "<a:t " * 500_000})))
    assert time.perf_counter() - started < 5


def test_secrets_are_hidden_and_the_report_has_them(tmp_path):
    (tmp_path / "README.md").write_text("# Shop\n\n## Setup\nSet the key to AKIAIOSFODNN7EXAMPLE before you start.\n", "utf-8")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "notes.md").write_text("# Notes\n\nSome words about the shop.\n", "utf-8")
    (tmp_path / "LICENSE.md").write_text("# License\n\nA long legal text.\n", "utf-8")
    (tmp_path / "talk.pptx").write_bytes(packed({"ppt/slides/slide1.xml": slide("Goals", "Sell plants")}))
    (tmp_path / "app.py").write_text("def f():\n    return 1\n", "utf-8")
    documents = build_report(tmp_path)["overview"]["documents"]
    assert [d["path"] for d in documents] == ["README.md", "talk.pptx", "docs/notes.md"]
    assert "AKIA" not in str(documents)
