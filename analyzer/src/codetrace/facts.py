"""What one file says, before anything is connected to other files."""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import cached_property

from .model import Symbol

# A string built from pieces: ("s", literal text) or ("v", variable expression).
Parts = list[tuple[str, str]]


@dataclass
class Arg:
    parts: Parts | None = None  # string or template
    name: str | None = None  # dotted name, or the id of an inline handler
    fields: dict[str, Arg] | None = None  # object literal
    call: Call | None = None
    items: list[Arg] | None = None  # list literal
    is_function: bool = False
    type: str | None = None  # Java: the type of a literal


@dataclass
class Call:
    caller: str
    receiver: tuple[str, ...]
    name: str
    line: int
    kind: str = "calls"
    args: list[Arg] = field(default_factory=list)
    kwargs: dict[str, Arg] = field(default_factory=dict)
    start: int = 0  # the line where its chain begins. `line` is where the name stands

    @property
    def text(self) -> str:
        return ".".join((*self.receiver, self.name))


@dataclass
class Import:
    module: str
    name: str | None  # None: the module itself; "default"; or an exported name
    line: int


@dataclass
class Decorator:
    target: str
    call: Call


@dataclass
class FileFacts:
    path: str
    language: str
    package: str = ""
    has_syntax_errors: bool = False
    symbols: dict[str, Symbol] = field(default_factory=dict)
    imports: dict[str, Import] = field(default_factory=dict)
    star_imports: list[str] = field(default_factory=list)
    static_imports: list[str] = field(default_factory=list)  # Java: import static Type.*
    calls: list[Call] = field(default_factory=list)
    decorators: list[Decorator] = field(default_factory=list)
    # Keyed by (scope id, name). A class id is the scope of its fields.
    locals: set[tuple[str, str]] = field(default_factory=set)
    types: dict[tuple[str, str], str] = field(default_factory=dict)
    inits: dict[tuple[str, str], Call] = field(default_factory=dict)
    assigned: set[tuple[str, str]] = field(default_factory=set)
    reassigned: set[tuple[str, str]] = field(default_factory=set)  # the value is not certain
    returns: dict[str, str] = field(default_factory=dict)  # function id -> declared return type
    strings: dict[tuple[str, str], Parts] = field(default_factory=dict)
    bases: dict[str, list[str]] = field(default_factory=dict)
    params: dict[str, list[str]] = field(default_factory=dict)
    signatures: dict[str, list[str]] = field(default_factory=dict)  # Java: declared parameter types
    lists: dict[tuple[str, str], list[Arg]] = field(default_factory=dict)  # const routes = [{...}]
    loops: list[tuple[str, str, str, int, int]] = field(default_factory=list)  # (scope, item, list, from, to)
    param_types: dict[str, list[tuple[str, int]]] = field(default_factory=dict)
    exports: dict[str, str] = field(default_factory=dict)  # exported name -> local name
    reexports: list[tuple[str, str, str | None]] = field(default_factory=list)  # (as, module, name or None for the module)

    @cached_property
    def module_id(self) -> str:
        return f"{self.path}::"
