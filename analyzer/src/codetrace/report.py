"""Everything a website needs to know about a project, as plain data."""

from __future__ import annotations

import tempfile
import time
from collections import Counter, defaultdict
from dataclasses import asdict
from pathlib import Path

from .analyze import Workspace, open_workspace
from .discover import is_test
from .documents import read_documents
from .flows import build_flows
from .guide import Guide
from .ingest import extract_zip
from .learn import Learn
from .open_questions import OpenBuilder
from .questions import Question, build_questions
from .quiz import plain
from .redact import redact
from .study import Study

MAX_TEXT = 200_000  # characters of one file
LINKS = {"calls", "creates", "renders", "event", "depends", "middleware", "implements"}


def report_of_zip(archive: str) -> dict:
    """Runs in a separate process, because the ZIP comes from a stranger."""
    with tempfile.TemporaryDirectory(prefix="codetrace-") as folder:
        root = Path(folder)
        extract_zip(Path(archive), root)
        inside = list(root.iterdir())
        while len(inside) == 1 and inside[0].is_dir():  # most ZIPs hold one folder with everything in it
            root = inside[0]
            inside = list(root.iterdir())
        return build_report(root)


def build_report(root: Path | str) -> dict:
    started = time.perf_counter()
    return report_on(open_workspace(root), started)


def report_on(space: Workspace, started: float) -> dict:
    project = space.project
    builder = OpenBuilder(space)
    study = Study(builder)
    questions = {q.id: q for q in (*builder.build(), *study.questions())}
    quiz = [q for q in map(safe, build_questions(space)) if q]
    guide = Guide(study, quiz, questions.values())
    explained = guide.build()
    learn = Learn(guide)
    learned = learn.build()
    questions |= {q.id: q for q in learn.questions()}
    return clean({
        "overview": {
            "summary": summary(project),
            "technologies": [{**t, "evidence": [asdict(e) for e in t["evidence"]]} for t in study.technologies()],
            "routes": routes(project),
            "models": models(project),
            "findings": [asdict(f) for f in study.findings()],
            "guide": explained,
            "learn": learned,
            "documents": read_documents(space.notes | space.texts, space.packed),
            "seconds": round(time.perf_counter() - started, 1),
        },
        "files": files(space, learn.steps),
        "quiz": [q.to_dict() for q in quiz],
        "open": [q.to_dict() for q in questions.values()],
    })


def safe(question: Question) -> Question | None:
    """Without secrets in its code and options. None if the options can't be told apart then."""
    question.code, question.prompt, question.explanation = (redact(t)[0] for t in (question.code, question.prompt, question.explanation))
    question.options = [redact(o)[0] for o in question.options]
    return question if len(set(question.options)) == len(question.options) else None


def summary(project) -> dict:
    reasons = Counter(u.reason for u in project.unresolved)
    return {
        "files": len(project.files),
        "tests": sum(f["test"] for f in project.files),
        "lines": sum(f["lines"] for f in project.files),
        "languages": dict(Counter(f["language"] for f in project.files).most_common()),
        "functions": sum(s.kind in ("function", "method") for s in project.symbols.values()),
        "links": len(project.edges),
        "routes": len(project.routes),
        "frameworks": sorted({r.framework for r in project.routes}),
        "requests": len(project.http_calls),
        "matched": sum(bool(c.route) for c in project.http_calls),
        "database": len(project.db_ops),
        "unresolved": reasons["unknown-receiver"] + reasons["not-found"],
        "external": reasons["external"],
        "skipped": dict(Counter(s["reason"] for s in project.skipped).most_common()),
        "broken": sum(f["syntax_errors"] for f in project.files),
    }


def routes(project) -> list[dict]:
    """Each route with its way from the screen to the database. Several callers of one route are joined."""
    found: dict[str, dict] = {}
    for flow in build_flows(project):
        route = flow.route
        item = found.setdefault(route.id, {
            "id": route.id, "method": route.method, "pattern": route.pattern, "path": route.path, "line": route.line,
            "framework": route.framework, "confidence": route.confidence, "handler": route.handler, "gaps": len(route.gaps),
            "senders": [], "guards": flow.guards,
            "steps": [{"id": e.dst, "depth": depth, "path": e.path, "line": e.line} for e, depth in flow.steps[:60]],
            "data": [{"action": o.action, "target": o.target, "path": o.path, "line": o.line, "by": o.caller}
                     for o in {(o.action, o.target, o.caller): o for o in flow.data}.values()][:40],
        })
        if flow.call:
            item["senders"].append({"id": flow.call.caller, "path": flow.call.path, "line": flow.call.line,
                                    "confidence": flow.call.confidence, "screens": [e.src for e in flow.ui]})
    return list(found.values())


def models(project) -> list[dict]:
    """The tables or collections, and the functions that use them."""
    found: dict[str, dict] = {}
    for op in project.db_ops:
        if op.target and not is_test(op.path):
            item = found.setdefault(op.target, {"name": op.target, "read": 0, "write": 0, "delete": 0, "query": 0, "functions": []})
            item[op.action] = item.get(op.action, 0) + 1
            if op.caller not in item["functions"]:
                item["functions"].append(op.caller)
    return sorted(found.values(), key=lambda m: -len(m["functions"]))


def files(space, steps: dict[str, list[dict]]) -> list[dict]:
    """Source text without secrets, the functions with their connections, and what the lines do in plain words."""
    project = space.project
    out, into, data = defaultdict(list), defaultdict(list), defaultdict(list)
    for edge in project.edges:
        if edge.kind in LINKS:
            out[edge.src].append({"id": edge.dst, "kind": edge.kind, "line": edge.line})
            into[edge.dst].append({"id": edge.src, "kind": edge.kind, "path": edge.path, "line": edge.line})
    for op in project.db_ops:
        data[op.caller].append({"action": op.action, "target": op.target, "line": op.line})
    symbols = defaultdict(list)
    for symbol in project.symbols.values():
        if symbol.kind != "module":
            symbols[symbol.path].append({
                "id": symbol.id, "name": symbol.name, "kind": symbol.kind, "line": symbol.line, "end": symbol.end_line,
                "uses": out[symbol.id][:50], "used_by": into[symbol.id][:50], "data": data[symbol.id][:50],
            })
    return [{
        "path": f["path"], "language": f["language"], "lines": f["lines"], "test": f["test"],
        "text": "\n".join(space.safe_lines(f["path"]))[:MAX_TEXT],
        "symbols": sorted(symbols[f["path"]], key=lambda s: s["line"]),
        "steps": steps.get(f["path"], []),
    } for f in project.files]


def clean(value):
    """Without invisible characters, which could hide something, and without broken ones, which a database refuses."""
    if isinstance(value, str):
        return plain(value).encode("utf-8", "replace").decode()
    if isinstance(value, dict):
        return {clean(k): clean(v) for k, v in value.items()}
    return [clean(v) for v in value] if isinstance(value, (list, tuple)) else value
