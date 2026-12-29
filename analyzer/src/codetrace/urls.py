"""Turn URL expressions and route patterns into comparable segments."""

from __future__ import annotations

import re

from .facts import Parts
from .resolve import Resolver

PARAM = "{}"
LOCAL_HOST = re.compile(r"^(localhost|127\.|0\.0\.0\.0|\[::1\])")


def flatten(resolver: Resolver, file: str, scope: str, parts: Parts, depth: int = 0) -> tuple[str, bool]:
    """Return (url, base_is_unknown). Unknown values inside the path become `{}`."""
    url, unknown_base = "", False
    for kind, value in parts:
        if kind == "s":
            url += value
            continue
        constant = resolver.constant(file, scope, value) if depth < 5 else None
        if constant:
            inner, inner_unknown = flatten(resolver, *constant, depth + 1)
            unknown_base = unknown_base or (inner_unknown and not url)
            url += inner
        elif url:
            url += PARAM
        else:
            unknown_base = True
    return url, unknown_base


def split_host(url: str) -> tuple[str | None, str]:
    match = re.match(r"^(?:https?:)?//([^/?#]+)(.*)$", url)
    return (match.group(1), match.group(2)) if match else (None, url)


def join(*pieces: str) -> str:
    joined = "/".join(p.strip("/") for p in pieces if p.strip("/"))
    return "/" + joined


def segments(url: str) -> list[str]:
    path = re.split(r"[?#]", url, maxsplit=1)[0]
    result = []
    for part in path.split("/"):
        if not part:
            continue
        if re.fullmatch(r"\{[^}]*\*\}|\*.*|:.+\*|\[\[?\.\.\..+\]", part) or part.startswith("{path:"):
            result.append("**")
        elif re.search(r"^:|^<.*>$|^\[.+\]$|^\{.*\}$", part):
            result.append(PARAM)
        else:
            # "/users{}" is a path followed by an optional query string built elsewhere
            result.append(part.removesuffix(PARAM) if part.endswith(PARAM) else part)
    return [r for r in result if r]


def matches(call: list[str], route: list[str]) -> int | None:
    """How specifically a route matches a call (higher is better), or None."""
    score = 0
    for index, expected in enumerate(route):
        if expected == "**":
            return score
        if index >= len(call):
            return None
        if expected == call[index]:
            score += 2 if expected != PARAM else 1
        elif expected != PARAM:
            return None
    return score if len(call) == len(route) else None
