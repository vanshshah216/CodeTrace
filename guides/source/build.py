"""Build the milestone guides as PDFs.

Usage, from this folder: uv run --no-project --with markdown --with pygments --with pypdf --with-editable ../../analyzer python build.py [milestone-3.md …]

Code excerpts, line numbers and example output come from the real code each time, so they can't be out of date.
The build stops if a guide names something that doesn't exist, or leaves a function out of its reference.
"""

from __future__ import annotations

import ast
import base64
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
from pygments.lexers import TextLexer, get_lexer_for_filename
from pygments.util import ClassNotFound
from pypdf import PdfReader, PdfWriter

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
# How a guide names a file, and where it is: `grade.py`, `server/jobs.py`, `web/lib/api.ts`, `root/compose.yaml`
ROOTS = {"server": PROJECT / "server" / "src" / "codetrace_server", "web": PROJECT / "web" / "src", "root": PROJECT,
         "": PROJECT / "analyzer" / "src" / "codetrace"}
EXAMPLE = HERE / "example"
GUIDES = {
    "milestone-1.md": "Milestone 1 - The project map.pdf", "milestone-2.md": "Milestone 2 - Computed questions.pdf",
    "milestone-3.md": "Milestone 3 - Your own words.pdf", "milestone-4.md": "Milestone 4 - The server.pdf",
    "milestone-5.md": "Milestone 5 - The website.pdf", "milestone-6.md": "Milestone 6 - Running it safely.pdf",
    "milestone-7.md": "Milestone 7 - Learning.pdf", "milestone-8.md": "Milestone 8 - The course.pdf",
}
BROWSERS = ["chrome", "msedge", r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]


FUNCTIONS: dict[str, dict[str, str]] = {}  # file -> its classes and functions, with their own description


def path_of(file: str) -> Path:
    root, _, rest = file.partition("/")
    return ROOTS[root] / rest if root in ROOTS and rest else ROOTS[""] / file


def definitions(file: str) -> dict[str, tuple[int, int]]:
    """Every class, function and constant in a file, with its first and last line."""
    found = {}
    path = path_of(file)
    named = FUNCTIONS[file] = {}
    if path.suffix != ".py":  # TypeScript: what begins at the left edge, up to the next line that ends there
        source = path.read_text("utf-8").split("\n")
        for number, line in enumerate(source, 1):
            if match := re.match(r"(?:export )?(?:default )?(?:async )?(?:function|const|type) (\w+)", line):
                last = number
                if not line.rstrip().endswith(";"):
                    last = next((n for n in range(number + 1, len(source) + 1) if re.match(r"[})\]]", source[n - 1]) and not source[n - 1].endswith("{")), number)
                found[match[1]] = (number, last)
        return found

    def look(node: ast.AST, prefix: str) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                first = min([child.lineno, *(d.lineno for d in child.decorator_list)])
                found[prefix + child.name] = (first, child.end_lineno)
                named[prefix + child.name] = " ".join((ast.get_docstring(child) or "").split("\n\n")[0].split())
                if isinstance(child, ast.ClassDef):
                    look(child, f"{prefix}{child.name}.")
            elif isinstance(child, (ast.Assign, ast.AnnAssign)) and not prefix:
                for target in child.targets if isinstance(child, ast.Assign) else [child.target]:
                    if isinstance(target, ast.Name):
                        found[target.id] = (child.lineno, child.end_lineno)

    look(ast.parse(path.read_text("utf-8")), "")
    return found


DEFINED = {
    f"{name}/{path}" if name else path: definitions(f"{name}/{path}" if name else path)
    for name, root in ROOTS.items() if name != "root"
    for path in sorted(p.relative_to(root).as_posix() for ending in ("*.py", "*.ts", "*.tsx") for p in root.rglob(ending))
}


def find(file: str, name: str) -> tuple[int, int]:
    if file not in DEFINED or name not in DEFINED[file]:
        sys.exit(f"{name} is not in {file}")
    return DEFINED[file][name]


def table(lines: list[tuple[int | str, str]], file: str, caption: str) -> str:
    """Highlighted code with its line numbers. Long lines wrap under themselves."""
    text = "\n".join(t for _, t in lines)
    try:
        lexer = get_lexer_for_filename(file, stripnl=False)
    except ClassNotFound:  # a Caddyfile
        lexer = TextLexer(stripnl=False)
    shown = highlight(text, lexer, HtmlFormatter(nowrap=True)).rstrip("\n").split("\n")
    rows = "".join(
        f"<tr><td class=num>{n}</td><td class=src style='padding-left:{indent}ch;text-indent:-{indent}ch'>{line or ' '}</td></tr>"
        for (n, raw), line in zip(lines, shown, strict=True) for indent in [len(raw) - len(raw.lstrip()) + 4])
    small = " short" if len(lines) <= 34 else ""
    return f"<figure class='listing{small}'><figcaption>{html.escape(caption)}</figcaption><table>{rows}</table></figure>"


def excerpt(file: str, name: str, start: str = "", end: str = "") -> str:
    """`name` is a function, or `-` for the whole file."""
    source = path_of(file).read_text("utf-8").rstrip().split("\n")
    first, last = find(file, name) if name != "-" else (1, len(source))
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
    elif name == "open":
        from codetrace.interview import facts as proven

        caption, text = "A real open question about the example shop, with its facts", f"{open_question(space, given).prompt}\n\n{proven(open_question(space, given))}"
    elif name == "checks":
        caption, text = "What the check makes of an AI's verdict. The answers are made up, the results are real", checks(open_question(space, given))
    elif name == "redacted":
        from codetrace.redact import redact

        source = (HERE / "figures" / given).read_text("utf-8").rstrip()
        caption, text = "Before, and what would be sent", f"{source}\n\n{'-' * 60}\n\n{redact(source)[0]}"
    elif name == "findings":
        from codetrace.open_questions import OpenBuilder
        from codetrace.study import Study

        found = Study(OpenBuilder(space)).findings()
        caption = "What an interviewer would ask about the example shop"
        text = "\n\n".join("\n".join([f"{f.text} {f.ask}", *(f"    {e.path}:{e.line}  {e.text}" for e in f.evidence)]) for f in found)
    elif name == "guide":
        from codetrace.guide import Guide
        from codetrace.open_questions import OpenBuilder
        from codetrace.study import Study

        builder = OpenBuilder(space)
        told = Guide(Study(builder), build_questions(space), builder.build()).build()
        caption = "How the example shop is explained"
        text = "\n\n".join("\n".join([s["title"], *(f"    {line}" for line in s["text"])]) for s in told["story"])
    elif name == "told":
        from codetrace.learn import walks

        said = {s["line"]: s["text"] for s in walks(space)[0][given]}
        caption = f"{given}, told in plain words"
        text = "\n".join(line for n, code in enumerate((EXAMPLE / given).read_text("utf-8").rstrip().split("\n"), 1)
                         for line in ([f"      {said[n]}"] if n in said else []) + [f"{n:>3}   {code}"])
    elif name == "design":
        from codetrace.guide import Guide
        from codetrace.learn import Learn
        from codetrace.open_questions import OpenBuilder
        from codetrace.study import Study

        builder = OpenBuilder(space)
        found = Learn(Guide(Study(builder), build_questions(space), builder.build())).build()["design"]["tight"]
        caption = "The first bottlenecks of the example shop"
        text = "\n\n".join("\n".join([t["title"], f"    {t['text']}", f"    Better: {t['better']}", *(f"    {e['path']}:{e['line']}  {e['text']}" for e in t["evidence"])]) for t in found)
    elif name == "plan":
        sys.path.insert(0, str(ROOTS["server"]))
        from datetime import date

        import progress

        days = progress.plan(date(2027, 1, 4), date(2027, 1, 11), 60, {"quiz": 120, "open": 25}, 6)
        caption = "A computed plan: one week, 60 minutes a day, 145 new questions and 6 weak ones"
        words = {"read": "read the project", "quiz": "quiz questions", "open": "written answers", "weak": "weak or due questions",
                 "interview": "mock interview", "introduction": "introduction"}
        text = "\n".join(f"{d['day']}  {d['focus']:<9} " + ", ".join(f"{x['count']} {words[x['kind']]}" if x["count"] > 1 else words[x["kind"]] for x in d["tasks"]) for d in days)
    else:
        sys.exit(f"unknown output {name}")
    return f"<figure class=out><figcaption>{html.escape(caption)}</figcaption><pre>{html.escape(text)}</pre></figure>"


def open_question(space, text: str):
    from codetrace.open_questions import build_open_questions

    return next(q for q in build_open_questions(space) if text in q.prompt)


def checks(question) -> str:
    from codetrace.grade import check

    tries = [  # the fact, what the AI says, and the words that it quotes from the answer
        ("operation", "stated", "the order is saved in the database", "First protect checks the token, then the order is saved in the database."),
        ("operation", "stated", "everything is stored safely", "First protect checks the token, then the order is saved in the database."),
        ("operation", "stated", "the order is deleted", "In the end the order is deleted."),
        ("guard", "stated", "the token is checked", "The token is checked, then the handler runs."),
        ("guard", "stated", "the total is checked", "The total is checked, then the handler runs."),
        ("guard", "stated", "the token is not checked", "I think the token is not checked."),
    ]
    lines = []
    for kind, verdict, quote, answer in tries:
        fact = next(f for f in question.facts if f.kind == kind)
        result, _, problem = check(verdict, quote, answer, fact, question)
        lines.append(f'Fact:    {fact.text}\nAnswer:  "{answer}"\nAI:      {verdict}, because of "{quote}"\nResult:  {result}{f" ({problem})" if problem else ""}')
    return "\n\n".join(lines)


MISSING: list[str] = []


def reference(files: list[str], notes: dict[str, str]) -> str:
    """Every class and function of the given files, with its line and what it does."""
    parts = []
    for file in files:
        rows = []
        for name, (first, _) in DEFINED[file].items():
            if name not in FUNCTIONS[file]:
                continue
            note = notes.pop(f"{file}::{name}", None) or FUNCTIONS[file][name]
            if not note:
                MISSING.append(f"{file}::{name}")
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
        if kind == "picture":
            data = base64.b64encode((HERE / "figures" / parts[0]).read_bytes()).decode()
            return keep(f"<figure class=shot><figcaption>{html.escape(parts[1])}</figcaption><img alt='' src='data:image/png;base64,{data}'></figure>")
        if kind == "reference":
            return keep(reference(rest.split(), notes))
        return sys.exit(f"unknown directive {kind}")

    source = re.sub(r"^::: (\w+) ?(.*)$", directive, source, flags=re.MULTILINE)
    source = re.sub(r"\[\[([\w./()\[\]-]+?):([\w.]+)\]\]", lambda m: f"<code class=at>{m[1]}:{find(m[1], m[2])[0]}</code>", source)
    source = re.sub(r"\{\{line ([\w./()\[\]-]+) ([\w.]+)\}\}", lambda m: str(find(m[1], m[2])[0]), source)
    source = re.sub(r"\{\{lines ([\w./()\[\]-]+)\}\}", lambda m: str(len(path_of(m[1]).read_text('utf-8').splitlines())), source)
    if MISSING:
        sys.exit("Neither reference.txt nor the code describes:\n" + "\n".join(MISSING))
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
    wanted = sys.argv[1:] or GUIDES
    for guide in wanted:
        build(guide, HERE.parent / GUIDES[guide])
