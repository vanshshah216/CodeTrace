"""Shared helpers for turning a syntax tree into facts."""

from __future__ import annotations

from tree_sitter import Language, Node, Parser

from ..facts import Call, FileFacts
from ..model import Symbol


def text(node: Node | None) -> str:
    return node.text.decode("utf-8", "replace") if node is not None and node.text else ""


def line(node: Node) -> int:
    return node.start_point[0] + 1


class Extractor:
    def __init__(self, path: str, source: bytes, language: str, grammar: Language):
        self.facts = FileFacts(path=path, language=language)
        self.root = Parser(grammar).parse(source).root_node
        self.facts.has_syntax_errors = self.root.has_error
        self.module = self.facts.module_id
        self._assigned = self.facts.assigned
        self.facts.symbols[self.module] = Symbol(
            self.module, path, "module", path, 1, self.root.end_point[0] + 1, language
        )

    def add_symbol(self, node: Node, name: str, kind: str, scope: str) -> str:
        prefix = "" if scope == self.module else scope.split("::", 1)[1] + "."
        base = f"{self.facts.path}::{prefix}{name}"
        symbol_id, n = base, 2
        while symbol_id in self.facts.symbols:  # overloads and redefinitions
            symbol_id, n = f"{base}#{n}", n + 1
        self.facts.symbols[symbol_id] = Symbol(
            symbol_id,
            name,
            kind,
            self.facts.path,
            line(node.child_by_field_name("name") or node),  # skips annotations above it
            node.end_point[0] + 1,
            self.facts.language,
            None if scope == self.module else scope,
        )
        return symbol_id

    def add_call(self, call: Call) -> Call:
        self.facts.calls.append(call)
        return call

    def note_assignment(self, key: tuple[str, str]) -> None:
        """Call for every assignment: a name given two values has no single type."""
        if key in self._assigned:
            self.facts.reassigned.add(key)
        self._assigned.add(key)

    def enclosing_class(self, scope: str | None) -> str | None:
        while scope and scope in self.facts.symbols:
            symbol = self.facts.symbols[scope]
            if symbol.kind in ("class", "interface"):
                return scope
            scope = symbol.parent
        return None
