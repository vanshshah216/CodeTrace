"""Map how a project works. Also: `codetrace quiz <source>`, `codetrace interview <source>` and `codetrace ai`."""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

from .ai import ai
from .analyze import analyze_directory, open_workspace
from .flows import Flow, build_flows
from .ingest import IngestError, open_project
from .interview import interview
from .isolate import run_limited
from .model import Project
from .questions import Question, build_questions
from .quiz import explain, pick, plain, run, show


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):  # Windows consoles often default to a narrow encoding
        stream.reconfigure(encoding="utf-8", errors="replace")
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["quiz"]:
        return quiz(argv[1:])
    if argv[:1] == ["interview"]:
        return interview(argv[1:])
    if argv[:1] == ["ai"]:
        return ai(argv[1:])
    parser = argparse.ArgumentParser(prog="codetrace", description=__doc__)
    parser.add_argument("source", help="project folder, ZIP file or GitHub link")
    parser.add_argument("--json", type=Path, metavar="FILE", help="also write the full result to FILE")
    parser.add_argument("--flows", type=int, default=5, metavar="N", help="request flows to print (default 5)")
    parser.add_argument("--route", metavar="TEXT", help="print every flow whose route contains TEXT")
    options = parser.parse_args(argv)
    try:
        with open_project(options.source) as root:
            report, full = run_limited(read_map, str(root), options.route, options.flows, options.json is not None)
    except IngestError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    print(report)
    if options.json:
        options.json.write_text(json.dumps(full, indent=1), encoding="utf-8")
        print(f"\nFull result written to {options.json}")
    return 0


def read_map(root: str, route: str | None, count: int, full: bool) -> tuple[str, dict | None]:
    """Runs in the separate process: the text to print, and the full result if it was asked for."""
    started = time.perf_counter()
    project = analyze_directory(root)
    elapsed = time.perf_counter() - started
    flows = build_flows(project)
    if route:
        chosen = [f for f in flows if route.lower() in f.route.id.lower()]
    else:  # the most complete stories first
        chosen = sorted(flows, key=lambda f: (f.call is None, not f.data, -len(f.steps)))[:count]
    report = [summary(project, elapsed), *(describe(flow, project) for flow in chosen)]
    return plain("\n\n".join(report)), project.to_dict() if full else None


def read_questions(root: str) -> list[dict]:
    """Runs in the separate process."""
    return [q.to_dict() for q in build_questions(open_workspace(root))]


def quiz(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="codetrace quiz", description="Answer questions computed from a project's code.")
    parser.add_argument("source", help="project folder, ZIP file or GitHub link")
    parser.add_argument("--count", type=int, default=10, metavar="N", help="questions to ask (default 10)")
    parser.add_argument("--skill", choices=["architecture", "api", "security", "data", "change", "debugging"])
    parser.add_argument("--seed", type=int, metavar="N", help="repeat the same choice of questions")
    parser.add_argument("--answers", action="store_true", help="print questions with their answers instead of asking")
    parser.add_argument("--json", type=Path, metavar="FILE", help="write every question to FILE instead of asking")
    options = parser.parse_args(argv)
    try:
        with open_project(options.source) as root:
            questions = [Question.from_dict(q) for q in run_limited(read_questions, str(root))]
    except IngestError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    questions = [q for q in questions if options.skill in (None, q.skill)]
    if not questions:
        print("Nothing in this project could be proven well enough to ask about.")
        return 1
    if options.json:
        options.json.write_text(json.dumps([q.to_dict() for q in questions], indent=1), encoding="utf-8")
        print(f"{len(questions)} questions written to {options.json}")
        return 0
    chosen = pick(questions, options.count, options.seed)
    print(f"{len(questions)} questions can be proven from this code. Here are {len(chosen)}.")
    if options.answers:
        for question in chosen:
            print(f"\n[{question.kind}]\n{show(question)}\n{explain(question)}")
    else:
        run(chosen)
    return 0


def summary(project: Project, elapsed: float) -> str:
    languages = Counter(f["language"] for f in project.files)
    reasons = Counter(u.reason for u in project.unresolved)
    unresolved = reasons["unknown-receiver"] + reasons["not-found"]
    linked = sum(1 for c in project.http_calls if c.route)
    skipped = Counter(s["reason"] for s in project.skipped)
    lines = [
        f"Analyzed {len(project.files)} files, {sum(f['lines'] for f in project.files):,} lines in {elapsed:.1f} s",
        "  Languages      " + ", ".join(f"{name} {count}" for name, count in languages.most_common()),
        f"  Definitions    {sum(1 for s in project.symbols.values() if s.kind != 'module')}",
        f"  Links          {len(project.edges)}",
        f"  Routes         {len(project.routes)} ({', '.join(sorted({r.framework for r in project.routes})) or 'none found'})",
        f"  HTTP calls     {len(project.http_calls)}, {linked} matched to a route",
        f"  Database use   {len(project.db_ops)}",
        f"  Not resolved   {unresolved} (plus {reasons['external']} calls into libraries)",
    ]
    if skipped:
        lines.append("  Skipped files  " + ", ".join(f"{count} {reason}" for reason, count in skipped.most_common()))
    broken = sum(1 for f in project.files if f["syntax_errors"])
    if broken:
        lines.append(f"  Warning        {broken} files have syntax the parser couldn't fully read")
    return "\n".join(lines)


def describe(flow: Flow, project: Project) -> str:
    def name(symbol_id: str) -> str:
        symbol = project.symbols[symbol_id]
        shown = symbol_id.split("::", 1)[1] or "(top of file)"
        return f"{shown}  [{symbol.path}:{symbol.line}]"

    lines = [f"{flow.route.method} {flow.route.pattern}  ({flow.route.framework}, {flow.confidence})"]
    for edge in flow.ui:
        lines.append(f"  screen    {name(edge.src)} {edge.kind}")
    if flow.call:
        lines.append(f"  request   {name(flow.call.caller)} sends {flow.call.method} {flow.call.url}  (line {flow.call.line})")
    else:
        lines.append("  request   nothing in this project calls it")
    lines += [f"  guard     {name(g)}" for g in flow.guards]
    lines.append(f"  handler   {name(flow.route.handler) if flow.route.handler else 'not resolved'}")
    lines += [f"  {'then':<9} {'  ' * (depth - 1)}{name(edge.dst)}" for edge, depth in flow.steps]
    for op in flow.data:
        lines.append(f"  data      {op.action} {op.target or '(unknown table)'} via {op.api}  [{op.path}:{op.line}]")
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
