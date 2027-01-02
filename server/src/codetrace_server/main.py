"""The API itself: which requests get in, and what every reply has in common."""

from __future__ import annotations

import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from .api import accounts, course, ideas, practice, preparation, projects, summary
from .config import LIMITS, settings
from .errors import Problem
from .logs import place

log = logging.getLogger("codetrace.api")
UPLOAD = "/api/projects/upload"
SAFE = {"GET", "HEAD", "OPTIONS"}
HEADERS = [
    (b"cache-control", b"no-store"), (b"x-content-type-options", b"nosniff"), (b"x-frame-options", b"DENY"), (b"referrer-policy", b"no-referrer"),
    (b"content-security-policy", b"default-src 'none'; frame-ancestors 'none'"), (b"cross-origin-resource-policy", b"same-origin"),
]


class Gate:
    """In front of everything: size, origin, headers and the log."""

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        started, status, number = time.perf_counter(), 500, uuid.uuid4().hex[:12]
        scope.setdefault("state", {})["request"] = number
        most = LIMITS.upload_bytes if scope["path"] == UPLOAD else LIMITS.json_bytes
        size = 0

        async def limited() -> Message:
            nonlocal size
            message = await receive()
            size += len(message.get("body", b""))
            if size > most:
                raise HTTPException(413)
            return message

        async def dressed(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                message["headers"] = [*message.get("headers", []), *HEADERS, (b"x-request-id", number.encode())]
            await send(message)

        try:
            if problem := refuse(scope, most):
                await problem(scope, receive, dressed)
            else:
                await self.app(scope, limited, dressed)
        finally:
            route = scope.get("route")
            log.info("request", extra={"request": number, "method": scope["method"], "route": getattr(route, "path", "unknown"), "status": status,
                                       "ms": round((time.perf_counter() - started) * 1000), "user": scope["state"].get("user")})
        return None


def refuse(scope: Scope, most: int) -> JSONResponse | None:
    headers = {name.lower(): value.decode("latin-1") for name, value in scope["headers"]}
    # A browser always names the page that sends a change. Another website can't pretend to be ours.
    if scope["method"] not in SAFE and headers.get(b"origin") != settings().origin:
        return failure(403, "This request came from another website.")
    if "\0" in scope["path"] or b"%00" in scope["query_string"]:
        return failure(400, "This request isn't possible.")
    length = headers.get(b"content-length", "")
    if length.isdigit() and int(length) > most:
        return failure(413, "This is too large.")
    return None


def failure(status: int, text: str) -> JSONResponse:
    return JSONResponse({"error": text}, status)


def create_app() -> FastAPI:
    app = FastAPI(title="CodeTrace", docs_url=None, redoc_url=None, openapi_url=None)
    for part in (accounts, projects, course, practice, summary, preparation, ideas):
        app.include_router(part.router, prefix="/api")

    @app.exception_handler(Problem)
    def problem(_: Request, error: Problem) -> JSONResponse:
        return failure(error.status, error.text)

    @app.exception_handler(RequestValidationError)
    def invalid(request: Request, error: RequestValidationError) -> JSONResponse:
        first = error.errors()[0]
        if first["loc"][0] == "path":
            return failure(404, "This doesn't exist, or it isn't yours.")
        if request.url.path.startswith("/api/auth/") and first["loc"][-1] == "name":
            return failure(422, "A name has 3 to 30 letters, digits, - or _.")
        return failure(422, f"Something is wrong with `{first['loc'][-1]}`.")

    @app.exception_handler(HTTPException)
    def http(_: Request, error: HTTPException) -> JSONResponse:
        texts = {404: "This address doesn't exist.", 413: "This is too large."}
        return failure(error.status_code, texts.get(error.status_code, "This request isn't possible."))

    @app.exception_handler(Exception)
    def broken(request: Request, error: Exception) -> JSONResponse:
        log.error("request failed", extra={"request": request.state.request, "place": place(error)})
        return failure(500, "Something went wrong on our side. Please try again.")

    app.add_middleware(Gate)
    return app
