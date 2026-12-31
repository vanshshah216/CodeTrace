import asyncio
import contextlib
import json
from datetime import UTC, datetime, timedelta

import pytest
from codetrace.ingest import IngestError
from conftest import FILES, ORIGIN, zipped
from sqlalchemy import func, select, update
from starlette.requests import ClientDisconnect

from codetrace_server import config, jobs, worker
from codetrace_server.db import File, Job, Project, Question, Upload


def test_a_zip_becomes_a_project(ada, shop, roles):
    project = ada("GET", f"/projects/{shop}", 200)
    assert (project["name"], project["state"], project["error"]) == ("shop", "ready", "")
    assert project["questions"]["quiz"] > 3 and project["questions"]["open"] > 5
    assert {r["pattern"] for r in project["overview"]["routes"]} == {"/api/orders", "/api/products", "/api/products/:id"}
    assert "Express" in {t["name"] for t in project["overview"]["technologies"]}
    guide = project["overview"]["guide"]
    assert [s["id"] for s in guide["story"]][:2] == ["server", "data"] and guide["example"]["steps"] and guide["about"] is None
    assert {f["path"] for part in guide["parts"] for f in part["files"]} == set(FILES)
    listed = ada("GET", "/projects", 200)[0]
    assert listed["summary"]["files"] == len(FILES) and "overview" not in listed
    with roles["owner"]() as db:
        assert db.scalar(select(func.count()).select_from(Upload)) == 0  # the ZIP is gone


def test_files_come_without_secrets(ada, shop, roles):
    files = ada("GET", f"/projects/{shop}/files", 200)
    assert [f["path"] for f in files] == sorted(FILES)
    file = ada("GET", f"/projects/{shop}/file?path=auth.js", 200)
    assert "[removed]" in file["text"] and file["symbols"][0]["name"] == "protect"
    assert {"line": 9, "text": "Only if `!req.user.isAdmin`. Answers the browser with status 403 (not allowed).", "ideas": ["http"]} in file["steps"]
    ada("GET", f"/projects/{shop}/file?path=../../etc/passwd", 404)
    with roles["owner"]() as db:
        everything = json.dumps([[f.text, f.symbols, f.steps] for f in db.scalars(select(File))]) + json.dumps([q.body for q in db.scalars(select(Question))])
    assert "SHOULD-NOT-BE-SEEN" not in everything + json.dumps(ada("GET", f"/projects/{shop}", 200))


def test_rename_allow_ai_and_delete(ada, shop, roles):
    assert ada("PATCH", f"/projects/{shop}", 200, json={"name": "My shop", "ai_allowed": True})["ai_allowed"]
    assert ada("GET", f"/projects/{shop}", 200)["name"] == "My shop"
    ada("PATCH", f"/projects/{shop}", 422, json={"name": " "})
    ada("DELETE", f"/projects/{shop}", 204)
    ada("GET", f"/projects/{shop}", 404)
    with roles["owner"]() as db:
        assert db.scalar(select(func.count()).select_from(Question)) == 0


@pytest.mark.parametrize(("data", "text"), [(b"PK\x03\x04 broken", "not a valid ZIP"), (zipped({"notes.txt": "hello"}), "No source code"),
                                            (zipped({"../../evil.py": "x = 1"}), "unsafe path")])
def test_a_bad_zip_fails_with_a_reason(ada, work, roles, data, text):
    number = ada("POST", "/projects/upload?name=x.zip", 202, content=data)["id"]
    assert work("offline") == ["failed"]
    project = ada("GET", f"/projects/{number}", 200)
    assert project["state"] == "failed" and text in project["error"]
    ada("GET", f"/projects/{number}/files", 409)
    with roles["owner"]() as db:
        assert db.scalar(select(func.count()).select_from(Upload)) == 0


def test_only_zips_of_a_normal_size(ada, visitor, monkeypatch):
    ada("POST", "/projects/upload?name=x.zip", 422, content=b"MZ program")
    small = config.Limits(upload_bytes=1000)
    monkeypatch.setattr("codetrace_server.main.LIMITS", small)
    ada("POST", "/projects/upload?name=x.zip", 413, content=b"PK" + b"x" * 2000)
    ada("POST", "/projects/upload?name=x.zip", 413, content=iter([b"PK", b"x" * 2000]))  # without telling the size first
    visitor("POST", "/projects/upload?name=x.zip", 401, content=b"PK")


def test_a_slow_upload_does_not_block_others(ada, bob, monkeypatch):
    monkeypatch.setattr("codetrace_server.api.projects.UPLOAD", 0.3)

    async def slowly():
        async def receive():
            await asyncio.sleep(2)
            return {"type": "http.disconnect"}

        sent = []
        headers = [(b"origin", ORIGIN.encode()), (b"cookie", f"codetrace={ada.http.cookies['codetrace']}".encode())]
        scope = {"type": "http", "method": "POST", "path": "/api/projects/upload", "raw_path": b"", "query_string": b"name=x.zip", "headers": headers,
                 "client": ("1.1.1.1", 1), "server": ("localhost", 80), "scheme": "http", "root_path": "", "http_version": "1.1"}

        async def send(message):
            sent.append(message)

        with contextlib.suppress(ClientDisconnect):
            await ada.http.app(scope, receive, send)
        return sent[0]["status"] if sent else None

    assert asyncio.run(slowly()) == 408
    bob.project()
    ada.project()


def test_an_empty_or_strange_file(ada):
    ada("POST", "/projects/upload?name=x.zip", 422, content=b"")


def test_a_normal_request_must_be_small(ada):
    assert "too large" in ada("POST", "/projects/github", 413, json={"url": "x" * 70_000})["error"]
    assert "too large" in ada("POST", "/projects/github", 413, content=iter([b"x" * 40_000] * 3), headers={"content-type": "application/json"})["error"]


@pytest.mark.parametrize("url", ["https://evil.example/a/b", "http://github.com/a/b", "https://github.com.evil.example/a/b", "file:///etc/passwd",
                                 "https://github.com@evil.example/a/b", "https://github.com/a/..", "http://169.254.169.254/latest", ""])
def test_only_github(ada, url):
    assert "github.com" in ada("POST", "/projects/github", 422, json={"url": url})["error"]


def test_github(ada, work, monkeypatch):
    asked = []
    monkeypatch.setattr(worker, "fetch_github", lambda url, archive, limits: asked.append(url) or archive.write_bytes(zipped()))
    number = ada("POST", "/projects/github", 202, json={"url": "https://github.com/ada/shop"})["id"]
    assert work("offline") == []  # not yet downloaded
    assert work("online") == ["done"]
    assert work("offline") == ["done"]
    project = ada("GET", f"/projects/{number}", 200)
    assert (project["state"], project["name"], asked) == ("ready", "shop", ["https://github.com/ada/shop"])


def test_a_private_repository_fails_at_once(ada, work, monkeypatch):
    def refuse(*_):
        raise IngestError("Couldn't download this repository.")

    monkeypatch.setattr(worker, "fetch_github", refuse)
    number = ada("POST", "/projects/github", 202, json={"url": "https://github.com/ada/secret"})["id"]
    assert work("online") == ["failed"]
    assert "Couldn't download" in ada("GET", f"/projects/{number}", 200)["error"]


def test_projects_are_limited(ada, monkeypatch):
    monkeypatch.setattr("codetrace_server.api.projects.LIMITS", config.Limits(projects=2))
    ada.project()
    ada.project()
    assert "Delete one" in ada("POST", "/projects/github", 409, json={"url": "https://github.com/a/b"})["error"]


def test_a_full_queue_accepts_nothing(ada, monkeypatch, roles):
    monkeypatch.setattr(jobs, "LIMITS", config.Limits(waiting_jobs=1))
    ada.project()
    ada("POST", "/projects/upload?name=b.zip", 503, content=zipped())
    assert len(ada("GET", "/projects", 200)) == 1  # the second one was not half saved


def test_one_person_cannot_fill_the_queue(ada, bob, monkeypatch):
    monkeypatch.setattr(jobs, "LIMITS", config.Limits(waiting_each=2))
    ada.project()
    ada.project()
    ada("POST", "/projects/upload?name=c.zip", 429, content=zipped())
    bob.project()


# --- the queue ------------------------------------------------------


def test_two_workers_never_get_the_same_job(ada, roles):
    ada.project()
    with roles["offline"]() as one, roles["offline"]() as two:
        first = jobs.borrow(one, "offline", "one")
        assert first and jobs.borrow(two, "offline", "two") is None


def test_at_the_same_moment_each_worker_gets_another_job(ada, roles):
    ada.project()
    ada.project()
    with roles["offline"]() as one, roles["offline"]() as two:
        free = select(Job.id).where(Job.state == "waiting").order_by(Job.id).limit(1).with_for_update(skip_locked=True)
        assert one.scalar(free) != two.scalar(free)


def run_out(roles):
    with roles["owner"]() as db:
        db.execute(update(Job).values(borrowed=datetime.now(UTC) - timedelta(seconds=1), ready=datetime.now(UTC) - timedelta(seconds=1)))
        db.commit()


def test_a_dead_worker_loses_its_job(ada, roles, work):
    number = ada.project()
    with roles["offline"]() as db:
        lost = jobs.borrow(db, "offline", "dead")
    run_out(roles)
    assert work("offline") == ["done"]
    assert worker.do(lost) == "lost"  # it comes back, but may not save anything any more
    with roles["offline"]() as db:
        assert not jobs.extend(db, lost)
    assert ada("GET", f"/projects/{number}", 200)["state"] == "ready"


def test_a_fault_is_tried_three_times(ada, roles, work, monkeypatch):
    number = ada.project()
    monkeypatch.setitem(worker.WORK, "analyze", lambda job: 1 / 0)
    ended = []
    for _ in range(3):
        ended += work("offline")
        run_out(roles)
    assert ended == ["later", "later", "failed"]
    project = ada("GET", f"/projects/{number}", 200)
    assert project["state"] == "failed" and "our side" in project["error"]


def test_a_job_that_kills_its_worker_is_given_up(ada, roles, monkeypatch):
    import threading

    number = ada.project()
    for _ in range(3):
        with roles["offline"]() as db:
            assert jobs.borrow(db, "offline", "dies")
        run_out(roles)
    monkeypatch.setattr(worker, "sessions", lambda: roles["offline"])
    stop = threading.Event()
    monkeypatch.setattr(stop, "wait", lambda *_: stop.set())
    worker.loop("offline", stop)
    assert ada("GET", f"/projects/{number}", 200)["state"] == "failed"


def test_a_project_deleted_during_the_analysis(ada, roles, monkeypatch):
    number = ada.project()
    monkeypatch.setattr(worker, "sessions", lambda: roles["offline"])
    with roles["offline"]() as db:
        job = jobs.borrow(db, "offline", "one")
    ada("DELETE", f"/projects/{number}", 204)
    assert worker.do(job) in ("lost", "failed")
    with roles["owner"]() as db:
        assert db.scalar(select(func.count()).select_from(Project)) == 0
