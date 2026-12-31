"""Accounts and the AI key."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from codetrace.gateway import SERVICES
from fastapi import APIRouter, Request, Response
from pydantic import StringConstraints
from sqlalchemy import delete, select, text
from sqlalchemy.exc import IntegrityError

from .. import included, limits, security
from ..config import settings
from ..db import AiKey, Login, User
from ..errors import Problem
from .common import Body, Db, Me, address, cookie_name

router = APIRouter()
DAYS = 30  # until a login ends
NAME = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=30, pattern=r"^[A-Za-z0-9_-]+$")]
PASSWORD = Annotated[str, StringConstraints(min_length=1, max_length=200)]
WRONG = "The name or password is wrong."


class Account(Body):
    name: NAME
    password: PASSWORD


class Recovery(Body):
    name: NAME
    code: Annotated[str, StringConstraints(max_length=60)]
    password: PASSWORD


class NewPassword(Body):
    old: PASSWORD
    new: PASSWORD


class Confirmed(Body):
    password: PASSWORD


class Ai(Body):
    service: Literal["groq", "gemini", "openrouter", "ollama"]
    key: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300, pattern=r"^[\x21-\x7e]*$")] = ""


def log_in(db: Db, user: User, response: Response) -> None:
    token = security.new_token()
    db.execute(delete(Login).where(Login.expires < datetime.now(UTC)))
    db.add(Login(token=security.fingerprint(token), user_id=user.id, expires=datetime.now(UTC) + timedelta(days=DAYS)))
    db.commit()
    response.set_cookie(cookie_name(), token, max_age=DAYS * 86_400, httponly=True, samesite="lax", secure=settings().secure, path="/")


def log_out_everywhere(db: Db, user: User) -> None:
    db.execute(delete(Login).where(Login.user_id == user.id))


def slow_down(db: Db, request: Request, name: str) -> None:
    """Before every check of a password or code."""
    caller, late = address(request), "Too many tries. Please wait 15 minutes."
    limits.limit(db, f"login:{caller}", 50, 900, late)
    limits.limit(db, f"login:{caller}:{name.lower()}", 10, 900, late)
    limits.limit(db, f"login::{name.lower()}", 100, 900, late)  # many computers against one account


@router.post("/auth/signup", status_code=201)
def signup(account: Account, request: Request, response: Response, db: Db) -> dict:
    if not settings().signup:
        raise Problem(403, "New accounts can't be created right now.")
    if problem := security.weak(account.password, account.name):
        raise Problem(422, problem)
    limits.limit(db, f"signup:{address(request)}", 10, 3600, "Too many new accounts from here. Please try again later.")
    code = security.new_recovery_code()
    user = User(name=account.name, name_key=account.name.lower(), password=security.hash_password(account.password),
                recovery=security.code_fingerprint(code))
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        raise Problem(409, "This name is taken.") from None
    log_in(db, user, response)
    return {"name": user.name, "recovery_code": code}


@router.post("/auth/login")
def login(account: Account, request: Request, response: Response, db: Db) -> dict:
    slow_down(db, request, account.name)
    user = db.scalar(select(User).where(User.name_key == account.name.lower()))
    if not security.check_password(user.password if user else None, account.password):
        raise Problem(401, WRONG)
    log_in(db, user, response)
    return {"name": user.name}


@router.post("/auth/logout", status_code=204)
def logout(request: Request, response: Response, db: Db) -> None:
    db.execute(delete(Login).where(Login.token == security.fingerprint(request.cookies.get(cookie_name(), ""))))
    db.commit()
    response.delete_cookie(cookie_name(), path="/", secure=settings().secure, httponly=True, samesite="lax")


@router.post("/auth/recover")
def recover(recovery: Recovery, request: Request, response: Response, db: Db) -> dict:
    """A code works once. The new one replaces it."""
    slow_down(db, request, recovery.name)
    if problem := security.weak(recovery.password, recovery.name):
        raise Problem(422, problem)
    user = db.scalar(select(User).where(User.name_key == recovery.name.lower(), User.recovery == security.code_fingerprint(recovery.code)).with_for_update())
    if not user:
        raise Problem(401, "The name or recovery code is wrong.")
    code = security.new_recovery_code()
    user.password, user.recovery = security.hash_password(recovery.password), security.code_fingerprint(code)
    log_out_everywhere(db, user)
    log_in(db, user, response)
    return {"name": user.name, "recovery_code": code}


@router.post("/auth/password")
def change_password(change: NewPassword, me: Me, request: Request, response: Response, db: Db) -> dict:
    slow_down(db, request, me.name)
    if not security.check_password(me.password, change.old):
        raise Problem(401, "The old password is wrong.")
    if problem := security.weak(change.new, me.name):
        raise Problem(422, problem)
    me.password = security.hash_password(change.new)
    log_out_everywhere(db, me)
    log_in(db, me, response)
    return {"name": me.name}


@router.get("/auth/me")
def who(me: Me, db: Db) -> dict:
    service = db.scalar(select(AiKey.service).where(AiKey.user_id == me.id))
    return {"name": me.name, "ai": service or included.offered(), "own_ai": bool(service), "share": settings().included_each,
            "ollama": bool(settings().ollama)}


@router.delete("/auth/me", status_code=204)
def delete_account(confirmed: Confirmed, me: Me, request: Request, response: Response, db: Db) -> None:
    slow_down(db, request, me.name)
    if not security.check_password(me.password, confirmed.password):
        raise Problem(401, "The password is wrong.")
    db.delete(me)
    db.commit()
    response.delete_cookie(cookie_name(), path="/", secure=settings().secure, httponly=True, samesite="lax")


@router.put("/ai")
def save_key(ai: Ai, me: Me, db: Db) -> dict:
    local = SERVICES[ai.service].local
    if local and not settings().ollama:
        raise Problem(422, "This server offers no local AI.")
    if not local and len(ai.key) < 20:
        raise Problem(422, "This doesn't look like a complete key.")
    db.execute(delete(AiKey).where(AiKey.user_id == me.id))
    db.add(AiKey(user_id=me.id, service=ai.service, sealed=None if local else security.seal(str(me.id), ai.key)))
    db.commit()
    return {"ai": ai.service}


@router.delete("/ai", status_code=204)
def remove_key(me: Me, db: Db) -> None:
    db.execute(delete(AiKey).where(AiKey.user_id == me.id))
    db.commit()


@router.get("/health")
def health(db: Db) -> dict:
    db.execute(text("select 1"))
    return {"ok": True}
