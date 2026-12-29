"""Decide which route a request reaches when more than one could match."""

from __future__ import annotations

import re

from .model import EXACT, Route
from .urls import PARAM, matches, segments

IN_ORDER = {"express", "fastapi"}  # the first route that matches wins, in the order they are registered
CONSTRAINED = re.compile(r":\w+\(|\{\w+:|[?+*]")  # `/:id(\d+)`, `{id:int}`, `/:id?`: may refuse some values


def constrained(pattern: str) -> bool:
    return any(CONSTRAINED.search(part) for part in pattern.split("/") if part and segments(part) != ["**"])


def places(route: Route) -> list[tuple[str, int]]:
    return [(path, line) for path, line, _ in route.mounts] + [(route.path, route.line)]


def registered_first(a: Route, b: Route) -> bool | None:
    """Whether `a` is registered before `b`. None if they are registered in unrelated places."""
    for (path_a, line_a), (path_b, line_b) in zip(places(a), places(b), strict=False):
        if path_a != path_b:
            return None
        if line_a != line_b:
            return line_a < line_b
    return None


def example(pattern: str, value: str = "42") -> str:
    """A concrete URL for a pattern: `/users/:id` gives `/users/42`."""
    return "/" + "/".join(value if s in (PARAM, "**") else s for s in segments(pattern))


def candidates(routes: list[Route], method: str, url: str) -> list[Route]:
    wanted = segments(url)
    return [r for r in routes if r.method in (method, "ANY") and matches(wanted, segments(r.pattern)) is not None]


def choose(routes: list[Route], method: str, url: str) -> Route | None:
    """The route that gets this request, or None if that can't be proven."""
    found = candidates(routes, method, url)
    if not found or any(r.confidence != EXACT for r in found) or len({r.framework for r in found}) > 1:
        return None
    if len(found) == 1:
        return found[0]
    if any(constrained(r.pattern) for r in found):
        return None
    if found[0].framework in IN_ORDER:
        for route in found:
            if all(registered_first(route, other) for other in found if other is not route):
                return route
        return None
    # Flask, Spring and Next.js prefer a fixed segment to a parameter, whatever the order.
    def fixed(route: Route) -> tuple[int, ...]:
        return tuple({PARAM: 1, "**": 2}.get(s, 0) for s in segments(route.pattern))

    found.sort(key=fixed)
    return found[0] if fixed(found[0]) != fixed(found[1]) else None
