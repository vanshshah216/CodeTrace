"""Follow a request from the screen to the database."""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field

from .discover import is_test
from .model import EXACT, LIKELY, DbOp, Edge, HttpCall, Project, Route

FORWARD = {"calls", "creates", "depends", "implements"}
UI = {"renders", "event", "calls"}


@dataclass
class Flow:
    route: Route
    call: HttpCall | None  # None when nothing in the project calls this route
    ui: list[Edge] = field(default_factory=list)  # from the outermost component to the caller
    guards: list[str] = field(default_factory=list)
    steps: list[tuple[Edge, int]] = field(default_factory=list)  # (edge, depth) after the handler
    data: list[DbOp] = field(default_factory=list)

    @property
    def confidence(self) -> str:
        certain = self.route.confidence == EXACT and (self.call is None or self.call.confidence == EXACT)
        return EXACT if certain else LIKELY


def build_flows(project: Project, max_depth: int = 8) -> list[Flow]:
    outgoing: dict[str, list[Edge]] = defaultdict(list)
    incoming: dict[str, list[Edge]] = defaultdict(list)
    for edge in project.edges:
        outgoing[edge.src].append(edge)
        if edge.kind in UI:
            incoming[edge.dst].append(edge)
    data: dict[str, list[DbOp]] = defaultdict(list)
    for op in project.db_ops:
        data[op.caller].append(op)
    callers: dict[str, list[HttpCall]] = defaultdict(list)
    for call in project.http_calls:
        if call.route and not is_test(call.path):
            callers[call.route].append(call)

    flows = []
    for route in project.routes:
        if is_test(route.path):
            continue
        guards = [e.dst for e in outgoing[route.id] if e.kind == "middleware"]
        steps = _walk([route.handler] if route.handler else [], outgoing, max_depth, skip=guards)
        reached = dict.fromkeys([route.handler, *(e.dst for e, _ in steps)])
        ops = [op for symbol in reached if symbol for op in data[symbol]]
        for call in callers.get(route.id) or [None]:
            ui = _path_from_screen(call.caller, incoming) if call else []
            flows.append(Flow(route, call, ui, guards, steps, ops))
    return flows


def _walk(start: list[str], outgoing: dict[str, list[Edge]], max_depth: int, skip: list[str]) -> list[tuple[Edge, int]]:
    """Depth-first, in source order, visiting each function once."""
    seen, steps = {*start, *skip}, []

    def visit(symbol: str, depth: int) -> None:
        if depth > max_depth:
            return
        for edge in sorted((e for e in outgoing[symbol] if e.kind in FORWARD), key=lambda e: e.line):
            if edge.dst not in seen:
                seen.add(edge.dst)
                steps.append((edge, depth))
                visit(edge.dst, depth + 1)

    for symbol in start:
        visit(symbol, 1)
    return steps


def _is_page(path: list[Edge]) -> bool:
    return bool(path) and path[0].path.rsplit("/", 1)[-1].startswith("page.")


def _path_from_screen(caller: str, incoming: dict[str, list[Edge]], limit: int = 6) -> list[Edge]:
    """The shortest chain of components and handlers that leads to the caller."""
    best: list[Edge] = []
    queue = deque([(caller, [])])
    seen = {caller}
    while queue:
        symbol, path = queue.popleft()
        if (len(path), _is_page(path)) > (len(best), _is_page(best)):
            best = path
        if len(path) == limit:
            continue
        for edge in incoming[symbol]:
            if edge.src not in seen and not is_test(edge.path):
                seen.add(edge.src)
                queue.append((edge.src, [edge, *path]))
    return best
