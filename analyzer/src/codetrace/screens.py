"""The pages that a visitor can open, and what each of them certainly does.

Next.js makes a page out of a file, and React Router out of a `<Route>`. A page counts only if its address is written out.
"""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, field
from functools import cached_property
from typing import TYPE_CHECKING

from tree_sitter import Node

from .discover import is_test
from .model import DbOp, Edge, HttpCall
from .syntax import inside

if TYPE_CHECKING:
    from .questions import Builder

ROUTER = re.compile(r"[\"'](?:react-router(?:-dom)?|wouter)[\"']")
DOES = {"calls", "creates", "renders", "event", "implements"}
TAGS = ("jsx_element", "jsx_self_closing_element")


@dataclass
class Screen:
    address: str  # "/orders/:id"
    component: str | None  # the function that shows it. None if it couldn't be found
    path: str  # where the address is declared
    line: int
    also: list[str] = field(default_factory=list)  # other addresses that show the same component

    @property
    def id(self) -> str:
        return f"page: {self.address}"

    @property
    def example(self) -> str:
        """An address as a visitor sees it: `/orders/42`."""
        return re.sub(r":\w+$", "42", self.address) if self.address.count(":") == 1 else self.address


class Screens:
    def __init__(self, builder: Builder):
        self.b, self.space, self.resolver = builder, builder.space, builder.space.resolver
        self._does: dict[str, dict[str, list[Edge]]] = {}

    @cached_property
    def all(self) -> list[Screen]:
        """One for each component, by address. The shortest address is the one to talk about."""
        found: dict[str, Screen] = {}
        for screen in sorted([*self._files(), *self._routes()], key=lambda s: (s.address.count("/"), len(s.address), s.address)):
            first = found.setdefault(screen.component or screen.id, screen)
            if first is not screen and screen.address not in (first.address, *first.also):
                first.also.append(screen.address)
        return sorted(found.values(), key=lambda s: s.address)

    @cached_property
    def known(self) -> list[Screen]:
        """Those whose component is known by a name."""
        return [s for s in self.all if self.b.named(s.component)]

    def does(self, screen: Screen) -> dict[str, list[Edge]]:
        """Every function of the project that the page certainly leads to, with the way there. Without ready-made parts."""
        if screen.component not in self._does:
            reached = self.b.reach.must(screen.component, DOES)
            self._does[screen.component] = {s: chain for s, chain in reached.items() if self.b.own(s)}
        return self._does[screen.component]

    def data(self, screen: Screen) -> list[tuple[DbOp, list[Edge]]]:
        """What the page does in the database itself, without a server in between."""
        found = {}
        for symbol, chain in self.does(screen).items():
            for op in self.b.reach.operations[symbol]:
                if op.target:
                    found.setdefault((symbol, op.action, op.target), (op, chain))
        return list(found.values())

    def sends(self, screen: Screen) -> list[tuple[HttpCall, list[Edge]]]:
        """The requests to the project's own server."""
        by_caller = defaultdict(list)
        for call in self.b.calls:
            if call.route:
                by_caller[call.caller].append(call)
        return [(call, chain) for symbol, chain in self.does(screen).items() for call in by_caller[symbol]]

    def shows(self, screen: Screen) -> list[Edge]:
        """The project's own components, right on the page."""
        found = {}
        for edge in self.b.reach.out[screen.component]:
            if edge.kind == "renders" and self.b.own(edge.dst) and self.b.named(edge.dst):
                found.setdefault(edge.dst, edge)
        return list(found.values())

    # --- Next.js --------------------------------------------------------

    def _files(self) -> Iterator[Screen]:
        modules = {i.module for f in self.space.files.values() for i in f.imports.values()}
        settings = [text for path, text in self.space.configs.items() if path.endswith("package.json")]
        if not any(m == "next" or m.startswith("next/") for m in modules) and not any(re.search(r"\"next\"\s*:", t) for t in settings):
            return
        for path, facts in self.space.files.items():
            match = re.search(r"(?:^|/)app/(?:(.*)/)?page\.[jt]sx?$", path)
            old = re.search(r"(?:^|/)pages/(.+)\.[jt]sx?$", path)
            if is_test(path) or "default" not in facts.exports or not (match or old):
                continue
            parts = ((match or old).group(1) or "").split("/")
            if match and any(p.startswith(("_", "(.")) for p in parts) or old and (parts[0] == "api" or parts[-1].startswith("_")):
                continue
            parts = [p for p in parts if p and not re.fullmatch(r"\(.*\)|@.*", p)]
            if old and parts[-1:] == ["index"]:
                parts.pop()
            target = self.resolver.exported(path, "default")
            component = target.value if target and target.kind == "symbol" else None
            line = self.b.symbols[component].line if component and self.b.symbols[component].path == path else 1
            yield Screen("/" + "/".join(map(_segment, parts)), component, path, line)

    # --- React Router ---------------------------------------------------

    def _routes(self) -> Iterator[Screen]:
        for path, facts in self.space.files.items():
            if is_test(path) or facts.language not in ("javascript", "typescript") or not ROUTER.search("\n".join(self.space.lines(path))):
                continue
            waiting: list[tuple[Node, str]] = [(self.b.tree(path), "")]
            while waiting:
                node, above = waiting.pop()
                given = _route(node)
                if given is None:
                    waiting += [(child, above) for child in node.named_children]
                    continue
                own, shown, children, row = given
                address = own if own.startswith("/") else f"{above.rstrip('/')}/{own}" if own else above
                if shown and address and "*" not in address:
                    target = self.resolver.callable(self.resolver.lookup(path, facts.module_id, shown))
                    component = target.value if target and target.kind == "symbol" else None
                    yield Screen("/" + address.strip("/"), component, path, row)
                waiting += [(child, address) for child in children]


def _segment(part: str) -> str:
    """`[id]` is `:id`, and `[...rest]` stands for one or more parts."""
    match = re.fullmatch(r"\[{1,2}(\.{3})?([\w-]+)\]{1,2}", part)
    return f":{match.group(2)}{'*' if match.group(1) else ''}" if match else part


def _route(node: Node) -> tuple[str, str, list[Node], int] | None:
    """(path, name of the component, what can hold more routes, line of the path) of `<Route path="/x" element={<X />} />` or `{ path: "/x", element: <X /> }`."""
    values: dict[str, Node | None] = {}
    if node.type in TAGS:
        tag = node.child_by_field_name("open_tag") or node
        name = _text(tag.child_by_field_name("name"))
        if not name.endswith("Route"):
            return None
        for attribute in tag.children_by_field_name("attribute"):
            if attribute.type == "jsx_attribute" and attribute.named_children:
                values[_text(attribute.named_children[0])] = attribute.named_children[1] if len(attribute.named_children) > 1 else None
        children = [c for c in node.named_children if c.type in (*TAGS, "jsx_expression")]
    elif node.type == "object":
        for pair in node.named_children:
            if pair.type == "pair":
                values[_text(pair.child_by_field_name("key"))] = pair.child_by_field_name("value")
        if "path" not in values and "index" not in values or not {"element", "Component", "component"} & values.keys():
            return None
        children = [values["children"]] if values.get("children") else []
    else:
        return None
    written = values.get("path")
    text = next((n for n in inside(written) if n.type in ("string", "template_string")), None) if written else None
    if written is not None and (text is None or "${" in _text(text)):
        return "*", "", children, 0  # an address that is put together while the program runs
    shown = next((values[k] for k in ("element", "component", "Component", "render", "children") if values.get(k) and k != "children"), None)
    if shown is None and node.type == "jsx_element":  # <Route path="/x"><X /></Route>
        shown = next((c for c in children if c.type in TAGS and not _tag(c).endswith("Route")), None)
    return _text(text)[1:-1] if text else "", _component(shown), children, (text or node).start_point[0] + 1


def _component(node: Node | None) -> str:
    """The page itself, not what is wrapped around it: `X` in `<RequireLogin><X /></RequireLogin>`."""
    while node is not None and node.type not in TAGS:
        if node.type == "identifier":
            return _text(node)
        node = next((n for n in inside(node) if n is not node and n.type in (*TAGS, "identifier")), None)
    while node is not None and (child := next((c for c in node.named_children if c.type in TAGS), None)) is not None:
        node = child
    return _tag(node) if node is not None else ""


def _tag(node: Node) -> str:
    return _text((node.child_by_field_name("open_tag") or node).child_by_field_name("name"))


def _text(node: Node | None) -> str:
    return node.text.decode("utf-8", "replace") if node is not None and node.text else ""
