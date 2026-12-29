"""What the operator uses: the secrets for the containers, and `status`."""

from datetime import UTC, datetime, timedelta

from codetrace_server import status
from codetrace_server.config import read
from codetrace_server.db import Job
from codetrace_server.security import seal, unseal
from codetrace_server.setup import make_secrets


def everything(folder):
    return {f.relative_to(folder).as_posix(): f.read_text("utf-8") for f in folder.rglob("*") if f.is_file()}


def test_each_container_gets_its_own_secrets(tmp_path):
    make_secrets(tmp_path)
    files = everything(tmp_path)
    owner = files["db/password"]
    assert len(owner) == 48
    for role in ("api", "online", "offline"):
        own = {name.split("/")[1] for name in files if name.startswith(f"{role}/")}
        assert own == {"database_url", *(["seal_public"] if role != "offline" else []), *(["seal_private"] if role == "online" else [])}
        assert f"codetrace_{role}:{files[f'migrate/{role}']}@db/codetrace" in files[f"{role}/database_url"]
        # No other password, and not the one of the owner
        others = {owner, *(files[f"migrate/{other}"] for other in ("api", "online", "offline") if other != role)}
        assert not any(other in text for other in others for name, text in files.items() if name.startswith(f"{role}/"))


def test_secrets_are_made_only_once(tmp_path):
    make_secrets(tmp_path)
    before = everything(tmp_path)
    make_secrets(tmp_path)
    assert everything(tmp_path) == before
    (tmp_path / "done").unlink()  # the first start was interrupted
    make_secrets(tmp_path)
    assert everything(tmp_path) != before


def test_the_seal_keys_belong_together(tmp_path, monkeypatch):
    make_secrets(tmp_path)
    monkeypatch.setenv("SEAL_PUBLIC_KEY_FILE", str(tmp_path / "api/seal_public"))
    monkeypatch.setenv("SEAL_PRIVATE_KEY_FILE", str(tmp_path / "online/seal_private"))
    from codetrace_server import config

    config.settings.cache_clear()
    assert unseal("somebody", seal("somebody", "a key")) == "a key"
    assert read("SEAL_PUBLIC_KEY") != read("SEAL_PRIVATE_KEY")
    config.settings.cache_clear()


def test_status_of_a_healthy_server(ada, shop, roles, capsys):
    assert status.show() == 0
    text = capsys.readouterr().out
    assert "Accounts: 1, projects: 1" in text and "analyze       1 done, 0 failed" in text and "Everything is all right." in text
    assert ada.name not in text


def test_status_finds_a_worker_that_stands_still(ada, roles):
    ada.project()
    with roles["api"]() as db:
        assert status.report(db, datetime.now(UTC))[1] == []
        lines, problems = status.report(db, datetime.now(UTC) + timedelta(minutes=6))
    assert problems == ["The offline worker is too slow, or it doesn't run."]
    assert any("offline worker: 1 open" in line for line in lines)


def test_status_finds_jobs_that_fail(ada, shop, roles):
    with roles["owner"]() as db:
        project = db.query(Job).first()
        for number in range(10):
            db.add(Job(queue="online", kind="grade", user_id=project.user_id, project_id=project.project_id, state="failed" if number < 3 else "done",
                       ended=datetime.now(UTC)))
        db.commit()
    with roles["api"]() as db:
        assert status.report(db, datetime.now(UTC))[1] == ["3 of 10 jobs of the kind grade failed."]
