"""Whatever is sent, the server gives a clear answer. A crash would be a way to disturb it, and its text could tell something about the inside."""

import json
import re
import time
from datetime import UTC, datetime, timedelta

import pytest
from pydantic import BaseModel
from test_rights import BODIES, addresses

from codetrace_server.api.common import Body
from codetrace_server.api.ideas import GROUPS, IDEAS

NASTY = [
    "\x00", "a\x00b", "\ud800", "\u202eabc", "%s%n{0}${x}", "' or 1=1 --", "../../etc/passwd", "\\", "%", "_" * 3000, "\r\nx-evil: 1", "🙂" * 500, " ", "",
    None, True, -1, 0, 2**31, 2**63, 2**70, 1e308, [], {}, [[]], [None], ["\x00"], [2**63], [0] * 5000, {"\x00": 1}, [{}] * 50,
]
RAW = [b"", b"{", b"null", b"[]", b'"x"', b"\xff\xfe\x00", b'{"a":' * 5000, b"[" * 60_000, b'{"text": NaN}', b'{"text": 1' + b"0" * 5000 + b"}",
       b'{"text":"\\ud800"}', b'{"text":"a","text":{}}']
PIECES = ["%00", "a%00b", "%ED%A0%80", "%FF", "..%2f..%2fetc%2fpasswd", "%27%20or%201=1", "x" * 6000, "-1", "%F0%9F%99%82"]
QUERIES = ["path={}", "name={}", "ahead={}", "today={}", "fork={}"]
ALL_BODIES = {
    **BODIES,
    "POST /projects/{project_id}/practices": {"mode": "quiz", "count": 1, "skill": "Routes", "about": "app.js"},
    "PATCH /projects/{project_id}": {"name": "shop", "ai_allowed": False},
    "PUT /projects/{project_id}/plan": {"interview": (datetime.now(UTC) + timedelta(days=9)).date().isoformat(), "minutes": 60},
    "PUT /projects/{project_id}/decisions": {"topic": "Express", "reason": "y", "option": "z", "drawback": "w"},
    "POST /projects/github": {"url": "https://github.com/a/b"},
    "POST /auth/signup": {"name": "somebody", "password": "x" * 20},
    "POST /auth/login": {"name": "somebody", "password": "x" * 20},
    "POST /auth/recover": {"name": "somebody", "code": "x" * 20, "recovery_code": "x" * 20, "password": "x" * 20},
    "POST /auth/password": {"password": "x" * 20, "old": "x" * 20, "new": "y" * 20},
    "PUT /ai": {"service": "groq", "key": "x" * 40},
}
STAYS = {"DELETE /projects/{project_id}", "DELETE /auth/me", "POST /auth/logout"}  # they would end the test
INSIDE = re.compile(r"Traceback|psycopg|sqlalchemy|pydantic|\bselect\b.*\bfrom\b|site-packages|codetrace_server", re.IGNORECASE)

LESSONS = {"groups": GROUPS, "ideas": IDEAS}  # they explain such words, and are the same for every request


@pytest.fixture
def target(app, ada, shop, monkeypatch):
    from codetrace_server import limits

    monkeypatch.setattr(limits, "limit", lambda *_, **__: None)  # otherwise nearly everything would only meet the limit
    practice = ada("POST", f"/projects/{shop}/practices", 201, json={"mode": "quiz", "count": 1})["id"]
    item = ada("GET", f"/practices/{practice}", 200)["answers"][0]
    numbers = {"project_id": shop, "practice_id": practice, "answer_id": item["id"], "question_id": item["question_id"], "name": "React", "lesson": "http", "chapter": "basics", "question": "tell-me"}
    return ada, [a for a in addresses(app) if " ".join(a) not in STAYS], lambda path: re.sub(r"{(\w+)}", lambda m: str(numbers[m[1]]), path)


def fire(person, problems, what, method, path, **more):
    start = time.perf_counter()
    reply = person.http.request(method, f"/api{path}", **more)
    took = time.perf_counter() - start
    if reply.status_code >= 500:
        problems.append(f"{reply.status_code}: {what}")
    elif INSIDE.search(reply.text) and reply.json() != LESSONS:
        problems.append(f"tells about the inside: {what}")
    elif reply.status_code >= 400 and set(reply.json()) != {"error"}:
        problems.append(f"no clear text: {what}")
    elif took > 5:
        problems.append(f"{took:.1f} s: {what}")


@pytest.mark.parametrize("part", range(4))  # so that they can run at the same time
def test_hostile_values_in_every_field(target, part):
    person, seen, real = target
    problems, shots = [], 0
    for method, path in [address for address in seen if " ".join(address) in ALL_BODIES][part::4]:
        for field in ALL_BODIES.get(f"{method} {path}", {}):
            for value in NASTY:
                body = {**ALL_BODIES[f"{method} {path}"], field: value}
                shots += 1
                fire(person, problems, f"{method} {path} {field}={json.dumps(value)[:40]}", method, real(path),
                     content=json.dumps(body).encode(), headers={"content-type": "application/json"})
    assert shots >= 100
    assert not problems, "\n".join(sorted(set(problems))[:40])


def test_hostile_bodies(target):
    person, seen, real = target
    problems = []
    for method, path in seen:
        if method != "GET":
            for body in RAW:
                fire(person, problems, f"{method} {path} {body[:20]}", method, real(path), content=body, headers={"content-type": "application/json"})
    assert not problems, "\n".join(sorted(set(problems))[:40])


@pytest.mark.parametrize("part", range(3))
def test_hostile_addresses(target, part):
    person, seen, real = target
    problems = []
    for method, path in seen[part::3]:
        for piece in PIECES:
            for name in re.findall(r"{\w+}", path):
                fire(person, problems, f"{method} {path} {name}={piece[:20]}", method, real(path.replace(name, "HERE")).replace("HERE", piece),
                     json=ALL_BODIES.get(f"{method} {path}", {}))
            if method == "GET":
                for query in QUERIES:
                    fire(person, problems, f"{method} {path}?{query.format(piece)[:30]}", method, f"{real(path)}?{query.format(piece)}")
    assert not problems, "\n".join(sorted(set(problems))[:40])


def test_no_body_can_hold_a_null_character(app, ada, shop):
    """Also the ones that the tests above don't reach, because an answer is only accepted once."""
    def below(kind):
        return {k for one in kind.__subclasses__() for k in (one, *below(one))}

    own = [kind for kind in below(BaseModel) if kind.__module__.startswith("codetrace_server.api")]
    assert len(own) > 10 and all(issubclass(kind, Body) for kind in own)
    practice = ada("POST", f"/projects/{shop}/practices", 201, json={"mode": "open", "count": 1})["id"]
    answer = ada("GET", f"/practices/{practice}", 200)["answers"][0]["id"]
    assert ada("POST", f"/answers/{answer}", 422, json={"text": "first\0second"})["error"] == "Something is wrong with `text`."
    ada("POST", f"/answers/{answer}", 200, json={"text": "first, second"})
