"""The result of an analysis: what exists in the project and how it connects."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

EXACT = "exact"  # proven through scope, import or declared type
LIKELY = "likely"  # a reasonable match that is not proven


@dataclass
class Symbol:
    id: str  # "<path>::<qualified name>"; the module itself is "<path>::"
    name: str
    kind: str  # module, class, interface, function, method, variable, handler
    path: str
    line: int
    end_line: int
    language: str
    parent: str | None = None


@dataclass(frozen=True)
class Edge:
    src: str
    dst: str
    kind: str  # calls, creates, renders, event, depends, middleware, implements, http
    path: str
    line: int
    confidence: str
    how: str


@dataclass
class Route:
    id: str
    method: str
    pattern: str
    handler: str | None
    path: str
    line: int
    framework: str
    confidence: str = EXACT
    own: str = ""  # the path as written at the route, before any prefix
    router: str = ""  # routes with the same value are tried in the order they are written
    mounts: list[tuple[str, int, str]] = field(default_factory=list)  # (file, line, prefix) from the app down
    gaps: list[str] = field(default_factory=list)  # code that runs before the handler but couldn't be identified


@dataclass
class HttpCall:
    caller: str
    method: str
    url: str
    path: str
    line: int
    route: str | None = None
    confidence: str | None = None
    note: str = ""


@dataclass
class DbOp:
    caller: str
    action: str  # read, write, delete, query
    target: str | None
    api: str
    path: str
    line: int


@dataclass
class Unresolved:
    caller: str
    text: str
    path: str
    line: int
    reason: str  # external, unknown-receiver, not-found


@dataclass
class Project:
    files: list[dict] = field(default_factory=list)
    skipped: list[dict] = field(default_factory=list)
    symbols: dict[str, Symbol] = field(default_factory=dict)
    edges: list[Edge] = field(default_factory=list)
    routes: list[Route] = field(default_factory=list)
    http_calls: list[HttpCall] = field(default_factory=list)
    db_ops: list[DbOp] = field(default_factory=list)
    unresolved: list[Unresolved] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)
