"""Compare detected routes with lists that were not produced by this tool. Usage: check_routes.py <folder of checkouts>"""

import json
import re
import sys
from pathlib import Path

from codetrace.urls import segments

repos = Path(sys.argv[1])
# The published RealWorld API: https://docs.realworld.show/specifications/backend/endpoints/
REALWORLD = """POST /users/login|POST /users|GET /user|PUT /user|GET /profiles/:u|POST /profiles/:u/follow|DELETE /profiles/:u/follow
GET /articles|GET /articles/feed|GET /articles/:s|POST /articles|PUT /articles/:s|DELETE /articles/:s|POST /articles/:s/comments
GET /articles/:s/comments|DELETE /articles/:s/comments/:id|POST /articles/:s/favorite|DELETE /articles/:s/favorite|GET /tags"""


def key(method, url):
    return method.upper(), tuple(segments(url))


def load(name):
    project = json.loads((repos / f"{name}.json").read_text("utf-8"))
    tests = {f["path"] for f in project["files"] if f["test"]}
    project["routes"] = [r for r in project["routes"] if r["path"] not in tests]
    return project


def report(name, source, expected, drop=""):
    if not (repos / f"{name}.json").exists():
        return
    project = load(name)
    found = {key(r["method"], r["pattern"].removeprefix(drop)) for r in project["routes"]}
    sure = {key(r["method"], r["pattern"].removeprefix(drop)) for r in project["routes"] if r["confidence"] == "exact"}
    print(f"{name}: {len(found & expected)}/{len(expected)} of the routes in {source}; missing {sorted(expected - found)}; "
          f"extra {sorted(found - expected)}; said 'exact' but not listed: {len(sure - expected)}")
    linked = sum(1 for c in project["http_calls"] if c["route"])
    if project["http_calls"]:
        print(f"    frontend calls linked: {linked}/{len(project['http_calls'])}")


def read(name, path):
    file = repos / name / "repo" / path
    return file.read_text("utf-8") if file.exists() else ""


def grep(name, folder, suffix, pattern):
    root = repos / name / "repo" / folder
    return [(f, m) for f in root.rglob(f"*{suffix}") for m in re.finditer(pattern, f.read_text("utf-8", "replace"), re.MULTILINE)]


spec = {key(*line.split(" ")) for line in re.split(r"[|\n]", REALWORLD)}
report("gothinkster_node-express-realworld-example-app", "the published API", spec)
report("gothinkster_spring-boot-realworld-example-app", "the published API", spec)
report("nsidnev_fastapi-realworld-example-app", "the published API", spec, "/api")
report("gothinkster_flask-realworld-example-app", "the published API", spec, "/api")

name = "fastapi_full-stack-fastapi-template"
client = read(name, "frontend/src/client/sdk.gen.ts")
report(name, "its generated API client", {key(*g) for g in re.findall(r"\)\.(get|post|put|patch|delete)<.*?url: '([^']+)'", client, re.DOTALL)})

name = "hagopj13_node-express-boilerplate"
report(name, "its README", {key(*g) for g in re.findall(r"`(GET|POST|PUT|PATCH|DELETE) (/v1/\S+)`", read(name, "README.md"))})

for name in ("mckaywrigley_chatbot-ui", "vercel_ai-chatbot"):
    handlers = grep(name, "app", "route.ts", r"^export (?:(?:async )?function|const) (GET|POST|PUT|PATCH|DELETE)\b")
    report(name, "its folder layout", {
        key(m.group(1), "/".join(p for p in f.parent.relative_to(repos / name / "repo/app").parts if not p.startswith("(")))
        for f, m in handlers})

# Counts by plain text search, where no list of endpoints exists
for name, folder, suffix, pattern in (
    ("miguelgrinberg_microblog", "app", ".py", r"^@\w+\.route\((.*)\)"),
    ("bradtraversy_proshop_mern", "backend", ".js", r"(?:\.|^)(?:get|post|put|delete)\(\s*(?:'/|\w+,|\w+\))"),
    ("adrianhajdin_project_mern_memories", "server", ".js", r"^router\.(?:get|post|put|patch|delete)\("),
    ("spring-projects_spring-petclinic", "src/main", ".java", r"^\s+@(?:Get|Post|Put|Delete|Patch)Mapping"),
    ("miguelgrinberg_flasky", "app", ".py", r"^@\w+\.route\((.*)\)"),
    ("teamhide_fastapi-boilerplate", "app", ".py", r"^@\w+\.(?:get|post|put|patch|delete)\("),
    ("basir_mern-amazona", "backend", ".js", r"^\w*(?:[rR]outer|app)\.(?:get|post|put|patch|delete)\("),
    ("santiq_bulletproof-nodejs", "src", ".ts", r"^\s+(?:route|app)\.(?:get|post|put|patch|delete|head)\("),
    ("callicoder_spring-security-react-ant-design-polls-app", "polling-app-server", ".java",
     r"^\s+@(?:Get|Post|Put|Delete|Patch)Mapping"),
):
    if (repos / f"{name}.json").exists():
        count = sum(max(1, len(re.findall(r"'(?:GET|POST|PUT|DELETE)'", m.group(1)))) if m.groups() else 1
                    for _, m in grep(name, folder, suffix, pattern))
        project = load(name)
        linked = sum(1 for c in project["http_calls"] if c["route"])
        print(f"{name}: {len(project['routes'])} routes, {count} by text search; "
              f"frontend calls linked {linked}/{len(project['http_calls'])}")

print("\nHTTP calls in the frontend: found by this tool / found by text search")
CALL = r"(?<![\w.])(?:[Aa]xios|API|api)(?:\.(?:get|post|put|patch|delete))?\(|(?<![\w.])fetch\((?!\))"
for name, folder, pattern, helpers in (
    ("bradtraversy_proshop_mern", "frontend/src", CALL, 0),
    ("basir_mern-amazona", "frontend/src", CALL, 0),
    ("adrianhajdin_project_mern_memories", "client/src", CALL, 0),
    ("mckaywrigley_chatbot-ui", ".", CALL, 0),
    ("callicoder_spring-security-react-ant-design-polls-app", "polling-app-client/src", r"\brequest\(\{|\bfetch\(", 1),
):
    if (repos / f"{name}.json").exists():
        lines = {(f, m.start()) for s in (".js", ".jsx", ".ts", ".tsx") for f, m in grep(name, folder, s, pattern)}
        print(f"    {name}: {len(load(name)['http_calls'])} / {len(lines) - helpers}")
