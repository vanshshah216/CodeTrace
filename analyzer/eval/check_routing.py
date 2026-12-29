"""Check answer keys about routing against the real Express, FastAPI and Flask.

Usage: check_routing.py <checkouts> <folder holding node_modules/express>
Needs fastapi, httpx and flask. The apps are built from dummy handlers: no project code runs.
"""

from __future__ import annotations

import json
import subprocess
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import cmp_to_key
from pathlib import Path

from codetrace.analyze import Workspace, open_workspace
from codetrace.drills import Drills
from codetrace.matching import example, registered_first
from codetrace.model import EXACT, Route
from codetrace.questions import Builder
from codetrace.urls import join, split_host


def name(route: Route) -> str:
    return f"{route.method} {route.pattern}"


def tree(routes: list[Route]) -> list[dict]:
    """Rebuild nested routers in the order the source registers them."""
    items: list[dict] = []
    order = sorted(routes, key=cmp_to_key(lambda a, b: {True: -1, False: 1, None: 0}[registered_first(a, b)]))
    for route in order:
        level, used = items, ""
        for path, line, prefix in route.mounts:
            at = f"{path}:{line}:{prefix}"
            if not level or level[-1].get("at") != at:
                level.append({"at": at, "path": prefix, "items": []})
            level, used = level[-1]["items"], join(used, prefix)
        rest = route.pattern.removeprefix(used) if used != "/" else route.pattern
        level.append({"method": route.method, "path": route.own if join(used, route.own) == route.pattern else rest, "id": name(route)})
    return items


def cases(root: Path) -> list[dict]:
    """Every routing question as (app, requests, what the key says)."""
    space = open_workspace(root)
    builder = Builder(space)
    by_name = {name(r): r for r in builder.certain()}
    found = []

    def case(kind: str, project, framework: str, checks: list[tuple[str, str, str, bool]]) -> None:
        routes = [r for r in project.routes if r.framework == framework and r.confidence == EXACT]
        found.append({"kind": kind, "framework": framework, "items": tree(routes), "checks": checks, "project": root.parent.name})

    for q in builder.matching():
        asked = q.prompt.split("`")[1].split(" ")
        case("matching", space.project, by_name[q.options[q.answer[0]].strip("`")].framework,
             [(*asked, o.strip("`"), i in q.answer) for i, o in enumerate(q.options)])
    for q in builder.full_paths():
        route = next(r for r in builder.certain() if r.id == q.about[0])
        method = "GET" if route.method == "ANY" else route.method
        case("full path", space.project, route.framework,
             [(method, example(o.strip("`")), name(route), i in q.answer) for i, o in enumerate(q.options)])

    changed: list[Workspace] = []
    original = Workspace.with_change
    Workspace.with_change = lambda self, path, text: changed.append(original(self, path, text)) or changed[-1]
    drills = Drills(builder)
    for q in drills.order():
        asked = q.prompt.split("client sends `")[1].split("`")[0].split(" ")
        case("route order", changed[-1].project, by_name[q.options[q.answer[0]].strip("`")].framework,
             [(*asked, o.strip("`"), i in q.answer) for i, o in enumerate(q.options)])
    calls = defaultdict(list)
    for call in builder.calls:
        if builder.named(call.caller) and call.route:
            calls[builder.label(call.caller)].append(call)
    routes = {r.id: r for r in builder.certain()}
    for q in drills.path():
        after, checks = changed[-1].project, []
        for i, option in enumerate(q.options):  # the handler is found by where it is written, not by its new path
            for call in calls[option]:
                old = routes[call.route]
                new = next(r for r in after.routes if (r.path, r.line, r.method) == (old.path, old.line, old.method))
                checks.append((old.method, example(split_host(call.url)[1]), name(new), i not in q.answer))
        case("renamed path", after, routes[q.about[0]].framework, checks)
    Workspace.with_change = original
    return found


def answering(text: str):
    def handler(**_):
        return text

    return handler


def fastapi(items: list[dict], requests: list[list[str]]) -> list[str | None]:
    from fastapi import APIRouter, FastAPI
    from fastapi.testclient import TestClient

    def plain(text: str):
        return lambda: text  # FastAPI would read **_ as a query parameter

    def fill(router, items):
        for item in items:
            if "items" in item:
                router.include_router(fill(APIRouter(), item["items"]), prefix=item["path"].rstrip("/"))
            else:
                router.add_api_route(item["path"] or "", plain(item["id"]), methods=[item["method"]])
        return router

    client = TestClient(fill(FastAPI(openapi_url=None), items))
    replies = [client.request(m, u) for m, u in requests]
    return [r.json() if r.status_code == 200 else None for r in replies]


def flask(items: list[dict], requests: list[list[str]]) -> list[str | None]:
    from flask import Flask

    app = Flask("check")

    def fill(prefix, items):
        for item in items:
            if "items" in item:
                fill(join(prefix, item["path"]), item["items"])
            else:
                app.add_url_rule(join(prefix, item["path"]), f"r{len(app.view_functions)}",
                                 answering(item["id"]), methods=[item["method"]])

    fill("", items)
    client = app.test_client()
    replies = [client.open(u, method=m) for m, u in requests]
    return [r.text if r.status_code == 200 else None for r in replies]


def main() -> None:
    roots = sorted(Path(sys.argv[1]).glob("*/repo"))
    with ProcessPoolExecutor(6) as pool:
        everything = [c for found in pool.map(cases, roots) for c in found]
    express = [c for c in everything if c["framework"] == "express"]
    spec = [{"items": c["items"], "requests": [k[:2] for k in c["checks"]]} for c in express]
    script = Path(__file__).with_name("oracle_express.mjs")
    out = subprocess.run(["node", str(script), sys.argv[2]], input=json.dumps(spec), capture_output=True, text=True, check=True)
    for case, answers in zip(express, json.loads(out.stdout), strict=True):
        case["answers"] = answers
    total, bad = Counter(), 0
    for case in everything:
        if case["framework"] in ("fastapi", "flask"):
            build = fastapi if case["framework"] == "fastapi" else flask
            case["answers"] = build(case["items"], [k[:2] for k in case["checks"]])
        if "answers" not in case:
            total[f"{case['framework']}: not checked"] += 1
            continue
        wrong = [(k, a) for k, a in zip(case["checks"], case["answers"], strict=True) if (a == k[2]) != k[3]]
        total[f"{case['framework']}: {case['kind']}"] += 1
        bad += bool(wrong)
        if wrong:
            print("DISAGREES", case["project"], case["kind"], wrong[:2])
    for label, count in sorted(total.items()):
        print(f"{count:4} {label}")
    print(f"{bad} questions disagree with the real framework")


if __name__ == "__main__":
    main()
