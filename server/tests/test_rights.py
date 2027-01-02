"""Nobody sees what belongs to somebody else, and each part of the server can do only its own work."""

import re
import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

BODIES = {
    "PATCH /projects/{project_id}": {"name": "mine now"},
    "POST /projects/{project_id}/practices": {"mode": "quiz"},
    "POST /answers/{answer_id}": {"choice": [0]},
    "POST /answers/{answer_id}/follow-up": {"text": "hello"},
    "POST /answers/{answer_id}/marks": {"verdicts": []},
    "POST /answers/{answer_id}/disputes": {"fact": -1, "wrong": "fact"},
    "PUT /projects/{project_id}/plan": {"interview": "2027-01-10", "minutes": 60},
    "PUT /projects/{project_id}/decisions": {"topic": "x", "reason": "y"},
    "POST /projects/{project_id}/claims": {"text": "Built with React"},
    "PUT /projects/{project_id}/course/{lesson}": {"done": True},
    "POST /projects/{project_id}/cards": {"key": "card:http:1", "known": True},
    "POST /projects/{project_id}/checks": {"key": "check:http:1", "choice": 0},
    "POST /projects/{project_id}/talks": {"lesson": "http", "form": "simpler"},
    "PUT /projects/{project_id}/prepare/{question}": {"done": True},
}
QUERY = {"/projects/{project_id}/file": "?path=app.js", "/projects/{project_id}/talks": "?lesson=http"}
OPEN = {"/auth/signup", "/auth/login", "/auth/logout", "/auth/recover", "/health"}


def addresses(app) -> list[tuple[str, str]]:
    """All of them, also those that somebody adds later."""
    found = []

    def walk(routes, prefix=""):
        for route in routes:
            if hasattr(route, "methods"):
                found.extend((m, (prefix + route.path).removeprefix("/api")) for m in route.methods - {"HEAD"})
            elif hasattr(route, "routes") or hasattr(route, "original_router"):
                walk(getattr(route, "routes", None) or route.original_router.routes, prefix + getattr(route, "prefix", ""))

    walk(app.routes)
    return sorted(set(found))


def test_every_address_is_closed_to_strangers(app, ada, bob, visitor, shop):
    practice = ada("POST", f"/projects/{shop}/practices", 201, json={"mode": "quiz", "count": 1})["id"]
    item = ada("GET", f"/practices/{practice}", 200)["answers"][0]
    numbers = {"project_id": shop, "practice_id": practice, "answer_id": item["id"], "question_id": item["question_id"], "name": "React", "lesson": "http", "chapter": "basics", "question": "tell-me"}
    seen = addresses(app)
    assert len(seen) > 30, seen
    checked = 0
    for method, path in seen:
        real = re.sub(r"{(\w+)}", lambda m: str(numbers[m[1]]), path) + QUERY.get(path, "")
        body = {"json": BODIES.get(f"{method} {path}", {})} if method != "GET" else {}
        if path not in OPEN:
            status = visitor.http.request(method, f"/api{real}", **body).status_code
            assert status == 401 or (status == 422 and "{" not in path), f"{method} {path} gave {status} without a login"
        if "{" in path:
            checked += 1
            assert bob.http.request(method, f"/api{real}", **body).status_code == 404, f"{method} {path} is open to others"
            other = re.sub(r"{\w+_id}", str(uuid.uuid4()), path)
            other = re.sub(r"{(\w+)}", lambda m: str(numbers[m[1]]), other) + QUERY.get(path, "")
            assert ada.http.request(method, f"/api{other}", **body).status_code == 404, f"{method} {path}"
    assert checked > 18
    assert ada("GET", f"/projects/{shop}", 200)["name"] == "shop"
    assert bob("GET", "/projects", 200) == []


def test_a_strange_number_is_not_found(ada):
    ada("GET", "/projects/1", 404)
    ada("GET", "/projects/../auth/me", 200)


@pytest.mark.parametrize(("role", "query"), [
    ("offline", "select * from users"), ("offline", "select * from logins"), ("offline", "select * from ai_keys"),
    ("offline", "select * from answers"), ("offline", "select * from questions"), ("offline", "select * from files"),
    ("offline", "select user_id from projects"), ("offline", "insert into jobs (queue, kind) values ('online', 'grade')"),
    ("offline", "delete from projects"), ("offline", "create table mine (a int)"),
    ("online", "select * from users"), ("online", "select * from logins"), ("online", "select * from files"), ("online", "select * from uploads"),
    ("online", "delete from projects"), ("online", "update projects set user_id = gen_random_uuid()"),
    ("offline", "select * from marks"), ("offline", "select * from talks"), ("online", "select * from marks"), ("online", "insert into talks (lesson) values ('http')"),
    ("online", "delete from talks"), ("online", "update talks set question = ''"), ("online", "select * from decisions"), ("api", "update talks set reply = '[]'"),
    ("api", "select sealed from ai_keys"), ("api", "select * from uploads"), ("api", "update files set text = ''"),
    ("api", "update jobs set state = 'done'"), ("api", "drop table users"), ("api", "create table mine (a int)"),
])
def test_what_a_role_must_not_do(roles, role, query):
    with roles[role]() as db, pytest.raises(ProgrammingError, match="permission denied|must be owner"):
        db.execute(text(query))


def test_the_offline_worker_sees_only_its_own_work(ada, shop, roles):
    ada("POST", "/projects/github", 202, json={"url": "https://github.com/a/b"})
    with roles["offline"]() as db:
        assert db.execute(text("select count(*) from jobs where queue = 'online'")).scalar() == 0
        # The finished project of Ada is out of its reach.
        assert db.execute(text("update projects set error = 'x'")).rowcount == 1
    with roles["owner"]() as db:
        assert db.execute(text("select count(*) from jobs where queue = 'online'")).scalar() == 1
