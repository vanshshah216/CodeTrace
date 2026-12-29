"""Build the milestone guides as PDFs.

Usage, from this folder: uv run --no-project --with markdown --with pygments --with pypdf --with-editable ../../analyzer python build.py

Code excerpts, line numbers and example output come from the real code each time, so they can't be out of date.
The build stops if a guide names something that doesn't exist, or leaves a function out of its reference.
"""

from __future__ import annotations

import ast
import html
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_for_filename
from pypdf import PdfReader, PdfWriter

HERE = Path(__file__).resolve().parent
CODE = HERE.parents[1] / "analyzer" / "src" / "codetrace"
EXAMPLE = HERE / "example"
GUIDES = {"milestone-1.md": "Milestone 1 - The project map.pdf", "milestone-2.md": "Milestone 2 - Computed questions.pdf"}
BROWSERS = ["chrome", "msedge", r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]


FUNCTIONS: dict[str, set[str]] = {}  # file -> its classes and functions


def definitions(path: Path) -> dict[str, tuple[int, int]]:
    """Every class, function and constant in a file, with its first and last line."""
    found = {}
    named = FUNCTIONS[path.relative_to(CODE).as_posix()] = set()

    def look(node: ast.AST, prefix: str) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.ClassDef)):
                first = min([child.lineno, *(d.lineno for d in child.decorator_list)])
                found[prefix + child.name] = (first, child.end_lineno)
                named.add(prefix + child.name)
                if isinstance(child, ast.ClassDef):
                    look(child, f"{prefix}{child.name}.")
            elif isinstance(child, (ast.Assign, ast.AnnAssign)) and not prefix:
                for target in child.targets if isinstance(child, ast.Assign) else [child.target]:
                    if isinstance(target, ast.Name):
                        found[target.id] = (child.lineno, child.end_lineno)

    look(ast.parse(path.read_text("utf-8")), "")
    return found


DEFINED = {p.relative_to(CODE).as_posix(): definitions(p) for p in CODE.rglob("*.py")}


def find(file: str, name: str) -> tuple[int, int]:
    if file not in DEFINED or name not in DEFINED[file]:
        sys.exit(f"{name} is not in {file}")
    return DEFINED[file][name]


def table(lines: list[tuple[int | str, str]], file: str, caption: str) -> str:
    """Highlighted code with its line numbers. Long lines wrap under themselves."""
    text = "\n".join(t for _, t in lines)
    shown = highlight(text, get_lexer_for_filename(file, stripnl=False), HtmlFormatter(nowrap=True)).rstrip("\n").split("\n")
    rows = "".join(
        f"<tr><td class=num>{n}</td><td class=src style='padding-left:{indent}ch;text-indent:-{indent}ch'>{line or ' '}</td></tr>"
        for (n, raw), line in zip(lines, shown, strict=True) for indent in [len(raw) - len(raw.lstrip()) + 4])
    small = " short" if len(lines) <= 34 else ""
    return f"<figure class='listing{small}'><figcaption>{html.escape(caption)}</figcaption><table>{rows}</table></figure>"


def excerpt(file: str, name: str, start: str = "", end: str = "") -> str:
    first, last = find(file, name)
    source = (CODE / file).read_text("utf-8").split("\n")
    if start:
        first = next((n for n in range(first, last + 1) if start in source[n - 1]), 0) or sys.exit(f"{start!r} is not in {file} {name}")
    if end:
        last = next((n for n in range(first, last + 1) if end in source[n - 1]), 0) or sys.exit(f"{end!r} is not in {file} {name}")
    picked = source[first - 1 : last]
    indent = min(len(x) - len(x.lstrip()) for x in picked if x.strip())
    return table([(n, x[indent:]) for n, x in enumerate(picked, first)], file, f"{file}, lines {first} to {last}")


def example(file: str) -> str:
    source = (EXAMPLE / file).read_text("utf-8").rstrip().split("\n")
    return table(list(enumerate(source, 1)), file, f"Example shop: {file}")


def output(name: str, given: str) -> str:
    """Real results from running the tool on the example shop."""
    from codetrace.analyze import open_workspace
    from codetrace.cli import describe
    from codetrace.flows import build_flows
    from codetrace.questions import build_questions
    from codetrace.quiz import explain, show
    from codetrace.reach import Reach

    space = open_workspace(EXAMPLE)
    if name == "flow":
        caption = f'codetrace example --route "{given}"'
        text = describe(next(f for f in build_flows(space.project) if given in f.route.id), space.project)
    elif name == "question":
        question = next(q for q in build_questions(space) if q.kind == given)
        caption, text = f"A real “{given}” question about the example shop", f"{show(question)}\n\n{explain(question)}"
    elif name == "calls":
        caption = f"The calls recorded for {given}"
        text = "\n".join(f"line {c.line:<3} {c.kind:<8} {c.text:<22} written in {c.caller}" for c in space.files[given].calls)
    elif name == "facts":
        facts, caption = space.files[given], f"Other facts recorded for {given}"
        text = "\n".join([
            "symbols   " + ", ".join(s.id.split("::")[1] for s in facts.symbols.values() if s.kind != "module"),
            "imports   " + ", ".join(f"{k} = {v.name or 'the module'} from {v.module}" for k, v in facts.imports.items()),
            "exports   " + ", ".join(facts.exports),
            "locals    " + ", ".join(f"{n} (in {s.split('::')[1]})" for s, n in sorted(facts.locals)),
        ])
    elif name == "reach":
        reach, caption = Reach(space), f"What {given} reaches"
        may = reach.may(given)
        names = lambda ids: ", ".join(sorted(i.split("::")[1] for i in ids))  # noqa: E731
        text = f"must     {names(reach.must(given))}\nmay      {names(may.symbols)}\nopaque   {may.opaque or 'no'}"
    else:
        sys.exit(f"unknown output {name}")
    return f"<figure class=out><figcaption>{html.escape(caption)}</figcaption><pre>{html.escape(text)}</pre></figure>"


def reference(files: list[str], notes: dict[str, str]) -> str:
    """Every class and function of the given files, with its line and what it does."""
    parts = []
    for file in files:
        rows = []
        for name, (first, _) in DEFINED[file].items():
            if name not in FUNCTIONS[file]:
                continue
            note = notes.pop(f"{file}::{name}", None) or sys.exit(f"reference.txt has no entry for {file}::{name}")
            shown = f"<td class=in><code>{name.split('.')[1]}</code></td>" if "." in name else f"<td><code>{name}</code></td>"
            rows.append(f"<tr><td class=num>{first}</td>{shown}<td>{inline(note)}</td></tr>")
        parts.append(f"<h3>{file}</h3><table class=ref>{''.join(rows)}</table>")
    return "".join(parts)


def read_notes() -> dict[str, str]:
    notes, file = {}, ""
    for line in (HERE / "reference.txt").read_text("utf-8").splitlines():
        if line.startswith("# "):
            file = line[2:]
        elif line.strip():
            name, _, note = line.partition(" | ")
            find(file, name)
            notes[f"{file}::{name}"] = note
    return notes


def inline(text: str) -> str:
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(text, quote=False))


def render(source: str) -> str:
    notes = read_notes()
    blocks: list[str] = []

    def keep(block: str) -> str:
        blocks.append(block)
        return f"\n\nBLOCK{len(blocks) - 1}END\n\n"

    def directive(match: re.Match) -> str:
        kind, rest = match.group(1), match.group(2).strip()
        parts = [p.strip() for p in rest.split(" | ")]
        if kind == "code":
            return keep(excerpt(*parts))
        if kind == "example":
            return keep(example(rest))
        if kind == "output":
            return keep(output(*parts))
        if kind == "figure":
            return keep(f"<figure class=art>{(HERE / 'figures' / rest).read_text('utf-8')}</figure>")
        if kind == "reference":
            return keep(reference(rest.split(), notes))
        return sys.exit(f"unknown directive {kind}")

    source = re.sub(r"^::: (\w+) ?(.*)$", directive, source, flags=re.MULTILINE)
    source = re.sub(r"\[\[([\w./]+):([\w.]+)\]\]", lambda m: f"<code class=at>{m[1]}:{find(m[1], m[2])[0]}</code>", source)
    source = re.sub(r"\{\{line ([\w./]+) ([\w.]+)\}\}", lambda m: str(find(m[1], m[2])[0]), source)
    source = re.sub(r"\{\{lines ([\w./]+)\}\}", lambda m: str(len((CODE / m[1]).read_text('utf-8').splitlines())), source)
    body = markdown.markdown(source, extensions=["tables", "fenced_code", "toc", "sane_lists", "attr_list", "md_in_html"])
    if left := re.search(r"\{\{.*?\}\}|\[\[.*?\]\]|^:::.*|markdown=.*", body, re.MULTILINE):
        sys.exit(f"not replaced: {left.group()}")
    return re.sub(r"(?:<p>)?BLOCK(\d+)END(?:</p>)?", lambda m: blocks[int(m[1])], body)


def contents(body: str, pages: dict[str, int]) -> str:
    rows = "".join(f"<li><a href='#{i}'>{t}</a><span>{pages.get(i, '')}</span></li>" for i, t in headings(body))
    return f"<nav><h2 class=plain>Contents</h2><ol>{rows}</ol></nav>"


def headings(body: str) -> list[tuple[str, str]]:
    return re.findall(r'<h2[^>]* id="([^"]+)"[^>]*>(.*?)</h2>', body)


def print_pdf(page: str, target: Path) -> None:
    browser = next((b for b in BROWSERS if shutil.which(b)), None) or sys.exit("Chrome or Edge is needed to make the PDF")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        source = Path(folder, "guide.html")
        source.write_text(page, "utf-8")
        subprocess.run([browser, "--headless", "--disable-gpu", f"--user-data-dir={folder}/profile", "--no-pdf-header-footer",
                        f"--print-to-pdf={target}", source.as_uri()], check=True, capture_output=True, timeout=120)


def build(name: str, target: Path) -> None:
    source = (HERE / name).read_text("utf-8")
    title = re.search(r"^# (.+)$", source, re.MULTILINE).group(1)
    body = render(source)
    style = (HERE / "style.css").read_text("utf-8") + HtmlFormatter(style="friendly").get_style_defs(".src")
    pages: dict[str, int] = {}
    with tempfile.TemporaryDirectory() as folder:
        draft = Path(folder, "draft.pdf")
        for _ in range(2):  # the first pass finds the page of each heading, the second prints them
            page = f"<!doctype html><html lang=en><meta charset=utf-8><title>{title}</title><style>{style}</style>{body}"
            print_pdf(page.replace("<p>CONTENTS</p>", contents(body, pages)), draft)
            reader = PdfReader(draft)
            places = {k.lstrip("/"): reader.get_destination_page_number(d) + 1 for k, d in reader.named_destinations.items()}
            pages = {i: places[i] for i, _ in headings(body)}
        writer = PdfWriter(clone_from=reader)
        for i, text in headings(body):
            writer.add_outline_item(title=html.unescape(re.sub("<[^>]+>", "", text)), page_number=pages[i] - 1)
        writer.add_metadata({"/Title": title})
        writer.write(target)
    print(f"{target.name}: {len(reader.pages)} pages")


if __name__ == "__main__":
    for guide, pdf in GUIDES.items():
        if (HERE / guide).exists():
            build(guide, HERE.parent / pdf)
