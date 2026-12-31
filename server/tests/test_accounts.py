from datetime import UTC, datetime, timedelta

import pytest
from conftest import GOOD, ORIGIN, Person
from sqlalchemy import select, update

from codetrace_server import security
from codetrace_server.db import AiKey, Login, User


def test_signup_login_logout(app, visitor, roles):
    code = visitor.signup()["recovery_code"]
    assert len(code) == 23
    assert visitor("GET", "/auth/me", 200) == {"name": "nobody", "ai": None, "own_ai": False, "share": 30, "ollama": True}
    visitor("POST", "/auth/logout", 204)
    visitor("GET", "/auth/me", 401)
    visitor("POST", "/auth/login", 200, json={"name": "NOBODY", "password": GOOD})
    visitor("GET", "/auth/me", 200)


def test_the_database_holds_only_hashes(app, visitor, roles):
    code = visitor.signup()["recovery_code"]
    cookie = visitor.http.cookies["codetrace"]
    with roles["owner"]() as db:
        user, login = db.scalar(select(User)), db.scalar(select(Login))
        assert user.password.startswith("$argon2id$")
        stored = f"{user.password}{user.recovery}{login.token}"
    assert not any(secret in stored for secret in (GOOD, code, code.replace("-", ""), cookie))


def test_the_cookie_is_out_of_reach_for_scripts(app, visitor):
    reply = visitor.http.post("/api/auth/signup", json={"name": "nobody", "password": GOOD})
    cookie = reply.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie and "path=/" in cookie


def test_the_cookie_needs_https_on_a_real_site(app, visitor, monkeypatch):
    from codetrace_server import config

    monkeypatch.setenv("ORIGIN", "https://codetrace.example")
    config.settings.cache_clear()
    reply = visitor.http.post("/api/auth/signup", json={"name": "nobody", "password": GOOD}, headers={"origin": "https://codetrace.example"})
    cookie = reply.headers["set-cookie"]
    assert cookie.startswith("__Host-codetrace=") and "Secure" in cookie


@pytest.mark.parametrize("password", ["short", "aaaaaaaaaaaaaaa", "password1234", "nobody-is-perfect", "123456789012", "qwertyuiop12"])
def test_weak_passwords_are_refused(visitor, password):
    assert visitor("POST", "/auth/signup", 422, json={"name": "nobody", "password": password})["error"]


@pytest.mark.parametrize("name", ["ab", "a" * 31, "a b c", "<script>", "ada@example.com", ""])
def test_only_simple_names(visitor, name):
    assert "3 to 30" in visitor("POST", "/auth/signup", 422, json={"name": name, "password": GOOD})["error"]


def test_a_name_exists_once(app, ada, visitor):
    visitor("POST", "/auth/signup", 409, json={"name": ada.name.upper(), "password": GOOD})


def test_wrong_name_and_wrong_password_look_the_same(ada, visitor):
    known = visitor("POST", "/auth/login", 401, json={"name": ada.name, "password": "wrong"})
    unknown = visitor("POST", "/auth/login", 401, json={"name": "someone-else", "password": "wrong"})
    assert known == unknown


def test_an_unknown_name_takes_as_long():
    calls = []
    real = security._hasher
    try:
        security._hasher = type("Spy", (), {"verify": lambda self, saved, password: calls.append(saved) or real.verify(saved, password)})()
        assert not security.check_password(None, "anything")
    finally:
        security._hasher = real
    assert calls == [security._nobody]


def test_guessing_is_stopped(ada, visitor):
    codes = [visitor.http.post("/api/auth/login", json={"name": ada.name, "password": "wrong"}).status_code for _ in range(12)]
    assert codes == [401] * 10 + [429] * 2
    visitor("POST", "/auth/login", 429, json={"name": ada.name, "password": GOOD})  # also for the right password


def test_an_invented_address_does_not_help(ada, visitor):
    """The last entry comes from our own proxy. Everything before it could be written by the caller."""

    def guess(forwarded: str, password: str = "wrong") -> int:
        return visitor.http.post("/api/auth/login", json={"name": ada.name, "password": password}, headers={"x-forwarded-for": forwarded}).status_code

    assert [guess(f"1.2.3.{n}, 10.0.0.9") for n in range(11)] == [401] * 10 + [429]
    assert guess("1.2.3.4, 10.0.0.8", GOOD) == 200


def test_recovery_works_once_and_ends_all_logins(app, visitor):
    code = visitor.signup()["recovery_code"]
    other = Person(app, "nobody")
    other("POST", "/auth/recover", 401, json={"name": "nobody", "code": "AAAAA-AAAAA-AAAAA-AAAAA", "password": "a new long password"})
    new = other("POST", "/auth/recover", 200, json={"name": "nobody", "code": code.lower().replace("-", " "), "password": "a new long password"})
    assert new["recovery_code"] != code
    visitor("GET", "/auth/me", 401)
    other("GET", "/auth/me", 200)
    visitor("POST", "/auth/recover", 401, json={"name": "nobody", "code": code, "password": "yet another password"})


def test_a_new_password_ends_other_logins(app, ada):
    other = Person(app, ada.name)
    other("POST", "/auth/login", 200, json={"name": ada.name, "password": GOOD})
    ada("POST", "/auth/password", 401, json={"old": "wrong", "new": "a new long password"})
    ada("POST", "/auth/password", 200, json={"old": GOOD, "new": "a new long password"})
    other("GET", "/auth/me", 401)
    ada("GET", "/auth/me", 200)


def test_deleting_the_account_deletes_everything(ada, shop, roles):
    ada("DELETE", "/auth/me", 401, json={"password": "wrong"})
    ada("DELETE", "/auth/me", 204, json={"password": GOOD})
    from codetrace_server.db import Base

    with roles["owner"]() as db:
        left = {t.name: db.execute(t.select()).first() for t in Base.metadata.sorted_tables if t.name != "rates"}
    assert not any(left.values()), left


def test_a_login_ends_after_a_while(ada, roles):
    with roles["owner"]() as db:
        db.execute(update(Login).values(expires=datetime.now(UTC) - timedelta(seconds=1)))
        db.commit()
    ada("GET", "/auth/me", 401)


def test_every_reply_has_the_protective_headers(ada, visitor):
    for reply in (ada.http.get("/api/auth/me"), visitor.http.get("/api/auth/me"), visitor.http.get("/api/nothing"), visitor.http.post("/api/auth/login", headers={"origin": "x"})):
        assert reply.headers["cache-control"] == "no-store" and reply.headers["x-content-type-options"] == "nosniff"
        assert "default-src 'none'" in reply.headers["content-security-policy"] and reply.headers["x-request-id"]


def test_an_ai_key_can_be_saved_but_never_read(ada, roles):
    secret = "gsk_" + "x" * 40
    assert ada("PUT", "/ai", 200, json={"service": "groq", "key": secret}) == {"ai": "groq"}
    me = ada("GET", "/auth/me", 200)
    assert me["ai"] == "groq" and secret not in str(me)
    with roles["owner"]() as db:
        saved = db.scalar(select(AiKey))
    assert secret.encode() not in saved.sealed
    assert security.unseal(str(saved.user_id), saved.sealed) == secret
    assert security.unseal("someone else", saved.sealed) is None
    ada("DELETE", "/ai", 204)
    assert ada("GET", "/auth/me", 200)["ai"] is None


@pytest.mark.parametrize("key", ["", "short", "with space " + "x" * 30, "line\nbreak" + "x" * 30])
def test_a_key_must_look_like_one(ada, key):
    ada("PUT", "/ai", 422, json={"service": "groq", "key": key})


@pytest.mark.parametrize("headers", [{"origin": "https://evil.example"}, {"origin": "null"}, {"origin": ""}, {"origin": ORIGIN + ".evil.example"}])
def test_other_websites_cannot_act_for_the_user(ada, headers):
    assert ada.http.post("/api/auth/logout", headers=headers).status_code == 403
    ada("GET", "/auth/me", 200)


def test_signup_can_be_closed(visitor, monkeypatch):
    from codetrace_server import config

    monkeypatch.setenv("SIGNUP", "off")
    config.settings.cache_clear()
    visitor("POST", "/auth/signup", 403, json={"name": "nobody", "password": GOOD})
