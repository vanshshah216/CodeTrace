"""The AI key that the person who runs the server offers to everybody."""

import threading
import time

import pytest
from test_practice import interview, read, verdicts

from codetrace_server import config, included, worker

SHARED = "gsk_" + "s" * 40
OWN = "gsk_" + "o" * 40
PLACE = {"INCLUDED_SERVICE": included.NAME, "INCLUDED_KEY": included.KEY}


@pytest.fixture
def secret(tmp_path, monkeypatch):
    """The folder that the containers share. Each one only gets its own part."""
    for part in ("api", "online"):
        (tmp_path / part).mkdir()
    for name, file in PLACE.items():
        monkeypatch.setenv(f"{name}_FILE", str(tmp_path / file))
    return tmp_path


@pytest.fixture
def offered(secret):
    included.save(secret, "groq", SHARED)


@pytest.fixture
def few(monkeypatch):
    def set_to(number):
        monkeypatch.setenv("INCLUDED_A_DAY", str(number))
        config.settings.cache_clear()

    return set_to


def allow(person, project):
    person("PATCH", f"/projects/{project}", 200, json={"ai_allowed": True})


def answer(person, project, text="protect runs first"):
    practice, first = interview(person, project)
    state = person("POST", f"/answers/{first['id']}", 200, json={"text": text})["state"]
    return state, lambda: next(a for a in read(person, practice) if a["id"] == first["id"])


def test_everybody_can_use_the_ai_without_a_key(ada, shop, offered, ai, work):
    me = ada("GET", "/auth/me", 200)
    assert (me["ai"], me["own_ai"], me["share"]) == ("groq", False, 30) and SHARED not in str(me)
    allow(ada, shop)
    ai.replies = [verdicts(*[("missing", "")] * 4)]
    state, now = answer(ada, shop)
    assert state == "grading" and work("online") == ["done"]
    assert ai.got[0][0] == f"Bearer {SHARED}" and now()["state"] == "follow-up"


def test_nothing_is_sent_before_the_person_allows_it(ada, shop, offered, ai, work):
    assert answer(ada, shop)[0] == "self"
    assert work("online") == [] and ai.got == []


def test_the_own_key_comes_first(ada, shop, offered, ai, work):
    ada("PUT", "/ai", 200, json={"service": "groq", "key": OWN})
    allow(ada, shop)
    ai.replies = [verdicts(*[("missing", "")] * 4)]
    answer(ada, shop)
    work("online")
    assert ai.got[0][0] == f"Bearer {OWN}" and ada("GET", "/auth/me", 200)["own_ai"]
    ada("DELETE", "/ai", 204)
    me = ada("GET", "/auth/me", 200)
    assert (me["ai"], me["own_ai"]) == ("groq", False)


def test_one_person_cannot_use_up_everything(ada, bob, shop, offered, few, ai, work):
    few(6)  # so two for each person
    allow(ada, shop)
    ai.replies = [verdicts(*[("missing", "")] * 4)]
    assert [answer(ada, shop)[0] for _ in range(3)] == ["grading", "grading", "self"]
    state, now = answer(ada, shop)
    assert state == "self" and "your share" in now()["error"] and now()["facts"]
    assert work("online") == ["done", "done"] and len(ai.got) == 2  # what is refused is really not sent
    other = bob.project()
    work("offline")
    allow(bob, other)
    assert answer(bob, other)[0] == "grading"


def test_the_limit_for_everybody_together(ada, bob, shop, offered, few, ai, work):
    few(1)
    allow(ada, shop)
    other = bob.project()
    work("offline")
    allow(bob, other)
    assert answer(ada, shop)[0] == "grading"
    state, now = answer(bob, other)
    assert state == "self" and "Everybody together" in now()["error"]


def test_the_marks_stay_when_the_limit_comes_in_the_middle(ada, shop, offered, few, ai, work):
    few(3)
    allow(ada, shop)
    ai.replies = [verdicts(("stated", "protect runs first"), *[("missing", "")] * 3)]
    _, now = answer(ada, shop)
    work("online")
    assert now()["state"] == "follow-up"
    ada("POST", f"/answers/{now()['id']}/follow-up", 200, json={"text": "It saves the order"})
    found = now()
    assert found["state"] == "done" and "was not compared" in found["error"] and found["marks"][0]["verdict"] == "stated" and found["score"] == 0.25


def test_the_limit_of_an_own_key_is_real(ada, shop, ai, work, monkeypatch):
    """The job used to be saved before the limit was checked, so it was sent all the same."""
    monkeypatch.setattr("codetrace_server.api.practice.LIMITS", config.Limits(ai_a_day=1))
    ada("PUT", "/ai", 200, json={"service": "groq", "key": OWN})
    allow(ada, shop)
    ai.replies = [verdicts(*[("missing", "")] * 4)]
    assert [answer(ada, shop)[0] for _ in range(3)] == ["grading", "self", "self"]
    assert work("online") == ["done"] and len(ai.got) == 1


def test_an_explanation_counts_too(ada, shop, offered, few, ai, work):
    few(3)
    allow(ada, shop)
    _, first = interview(ada, shop)
    path = f"/questions/{first['question_id']}/explanation"
    assert answer(ada, shop)[0] == "grading"
    assert "your share" in ada("POST", path, 429)["error"]
    assert ada("GET", path, 200) == {}


def test_a_refused_key_does_not_blame_the_person(ada, shop, offered, ai, work):
    allow(ada, shop)
    ai.replies = [401]
    _, now = answer(ada, shop)
    assert work("online") == ["failed"]
    assert "the key of this server" in now()["error"] and SHARED not in str(now())


def test_the_api_never_sees_the_key(secret, offered):
    assert (secret / "api/included_service").read_text("utf-8") == "groq"
    assert not any(SHARED in f.read_text("utf-8") for f in (secret / "api").iterdir())
    assert included.service().own_key == SHARED and SHARED not in repr(included.service())


def test_a_new_key_counts_at_once_and_can_be_removed(secret, offered):
    included.save(secret, "gemini", OWN)
    assert (included.offered(), included.service().name, included.service().own_key) == ("gemini", "gemini", OWN)
    assert "off" in included.ask(secret, "off")
    assert included.offered() is None and included.service() is None and not [f for f in secret.rglob("*") if f.is_file()]


@pytest.mark.parametrize("typed", ["", "short", "with space " + "x" * 30, "gsk_" + "x" * 30 + "\n\x1b[A", "gsk_ä" + "x" * 30, "x" * 200, (OWN + "\n").strip() * 2, OWN * 3 + OWN[:27]])
def test_a_wrong_key_changes_nothing(secret, offered, monkeypatch, typed):
    monkeypatch.setattr("getpass.getpass", lambda _: typed)
    with pytest.raises(SystemExit):
        included.ask(secret, "groq")
    assert included.service().own_key == SHARED


def test_after_a_mistake_it_asks_again(secret, monkeypatch, capsys):
    tries = iter(["", SHARED * 2, SHARED])
    monkeypatch.setattr("getpass.getpass", lambda _: next(tries))
    assert "Saved (44 characters)" in included.ask(secret, "groq")
    shown = capsys.readouterr().out
    assert "too short" in shown and "88 characters" in shown and "more than once" in shown and SHARED not in shown


def test_the_key_is_never_printed(secret, monkeypatch, capsys):
    monkeypatch.setattr("getpass.getpass", lambda _: f"  {SHARED}\n")
    shown = included.ask(secret, "groq")
    assert included.service().own_key == SHARED and SHARED not in shown + capsys.readouterr().out
    for unknown in ("ollama", "openai", "../x"):
        with pytest.raises(SystemExit):
            included.ask(secret, unknown)


@pytest.mark.parametrize("text", ["", "nonsense", "groq", "groq\n", "\n" + SHARED])
def test_a_damaged_file_means_no_ai(secret, text):
    (secret / included.KEY).write_text(text, "utf-8")
    (secret / included.NAME).write_text(text.split("\n")[0].replace("groq", "other"), "utf-8")
    assert included.service() is None and included.offered() is None


def test_the_small_example(offered, ai, capsys):
    ai.replies = [{"quote": "It adds both numbers", "verdict": "stated"}]
    assert included.test() == 0 and "works" in capsys.readouterr().out
    ai.replies = [{"quote": "", "verdict": "missing"}]
    assert included.test() == 1 and "WRONG" in capsys.readouterr().out
    ai.replies = [401]
    assert included.test() == 1 and SHARED not in capsys.readouterr().out


def test_shared_requests_wait_for_each_other(offered):
    from codetrace.gateway import Gateway

    running, most = 0, 0

    def one():
        nonlocal running, most
        with worker.turn(Gateway(lambda *_: True, [included.service()], None)):
            running += 1
            most = max(most, running)
            time.sleep(0.02)
            running -= 1

    threads = [threading.Thread(target=one) for _ in range(5)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert most == 1
