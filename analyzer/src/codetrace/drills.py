"""Break-it drills: change one thing in the project, then ask what it breaks.

The change is made to a copy of the source in memory. The analyzer reads the changed project
again, and the difference between the two maps is the answer. Nothing is ever executed.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterator

from .analyze import Workspace
from .discover import is_test
from .matching import IN_ORDER, candidates, choose, example, places, registered_first
from .model import EXACT, Route
from .questions import FUNCTIONS, Builder, Evidence, Question
from .syntax import leaves, parse, statement_at
from .urls import PARAM, segments

SWAPS = {
    "===": "!==", "!==": "===", "==": "!=", "!=": "==", "<": ">", ">": "<", "<=": ">=", ">=": "<=",
    "&&": "||", "||": "&&", "and": "or", "or": "and", "is": "is not", "is not": "is", "in": "not in", "not in": "in",
}
COMPARISONS = {"binary_expression", "comparison_operator", "boolean_operator"}
REMOVED = {"!": {"unary_expression"}, "not": {"not_operator"}, "await": {"await_expression", "await"}}
MOST_LINES = 80
PER_KIND = 12  # each drill reads the project again


class Drills:
    def __init__(self, builder: Builder):
        self.b, self.space = builder, builder.space
        self.symbols = builder.symbols

    def build(self) -> list[Question]:
        found = []
        for kind in (self.order, self.path, self.guard, self.line):
            made: dict[str, Question] = {}
            for question in kind():
                made.setdefault(question.id, question)
                if len(made) == PER_KIND and kind != self.line:
                    break
            found += made.values()
        return found

    def spread(self, items: list, key=str) -> list:
        """A fixed but mixed order, so the drills don't all come from the first file."""
        return sorted(items, key=lambda i: hashlib.sha256(key(i).encode()).hexdigest())

    # --- drills ---------------------------------------------------------

    def order(self) -> Iterator[Question]:
        """Move `/:id` above `/profile`: who answers `/profile` now?"""
        routes = self.b.certain()
        for fixed in self.spread([r for r in routes if r.framework in IN_ORDER and PARAM not in segments(r.pattern)], lambda r: r.id):
            method = "GET" if fixed.method == "ANY" else fixed.method
            url = example(fixed.pattern)
            for general in candidates(routes, method, url):
                if general is fixed or general.path != fixed.path or not registered_first(fixed, general):
                    continue
                moved = self.move_above(general, fixed)
                after = self.space.with_change(fixed.path, moved) if moved else None
                winner = choose(after.project.routes, method, url) if after else None
                if not winner or winner.pattern != general.pattern or winner.handler == fixed.handler:
                    continue
                others = [r for r in routes if r.path == fixed.path and r not in (fixed, general)]
                question = self.b.ask(
                    "route order", "debugging", 3,
                    f"Someone moves this code above `{fixed.method} {fixed.pattern}` in {self.b.short(fixed.path)}. "
                    f"Then a client sends `{method} {url}`. Which route gets the request?",
                    [f"`{general.method} {general.pattern}`"], [f"`{r.method} {r.pattern}`" for r in [fixed, *others]],
                    f"The first route that matches wins. `{general.pattern}` also matches `{url}`, with "
                    f"`{segments(url)[-1]}` as the parameter, so the handler for `{fixed.pattern}` is never reached.",
                    [self.b.at(general.path, general.line), self.b.at(fixed.path, fixed.line)],
                    code=self.b.statement(general.path, general.line), about=[fixed.id, general.id],
                )
                if question:
                    yield question

    def move_above(self, moved: Route, target: Route) -> str | None:
        """The file with one route's statement placed before another's."""
        lines = self.space.lines(moved.path)
        tree = self.b.tree(moved.path)
        a, b = statement_at(tree, moved.line), statement_at(tree, target.line)
        if a is None or b is None or a == b or a.parent != b.parent or a.start_point[0] <= b.end_point[0]:
            return None
        for node in (a, b):  # only whole lines can be moved
            before = lines[node.start_point[0]].encode()[: node.start_point[1]]
            after = lines[node.end_point[0]].encode()[node.end_point[1] :]
            if before.strip() or after.strip(b" ;"):
                return None
        start, end, to = a.start_point[0], a.end_point[0] + 1, b.start_point[0]
        return "\n".join([*lines[:to], *lines[start:end], *lines[to:start], *lines[end:]])

    def path(self) -> Iterator[Question]:
        """Rename part of a path on the server: which frontend functions lose their route?"""
        used = {c.route for c in self.b.calls if c.confidence == EXACT}
        routes = [r for r in self.b.certain() if r.id in used]
        sites = {(path, line): prefix for r in routes for path, line, prefix in r.mounts if prefix.strip("/")}
        sites |= {(r.path, r.line): r.own for r in routes if r.own.strip("/") and r.framework != "next"}
        for (path, line), text in self.spread(list(sites.items())):
            renamed = self.rename(text)
            changed = self.replace(path, line, rf"([\"'`]){re.escape(text)}\1", rf"\g<1>{renamed}\g<1>") if renamed else None
            if not changed:
                continue
            after = self.space.with_change(path, changed)
            now = {(c.caller, c.line, c.method, c.url): c for c in after.project.http_calls}
            handlers = {r.id: r.handler for r in after.project.routes}
            lost, kept = {}, {}
            unclear: set[str] = set()
            for call in self.b.calls:
                later = now.get((call.caller, call.line, call.method, call.url))
                before = next((r for r in routes if r.id == call.route), None)
                if call.confidence != EXACT or not before or not later or (later.route and later.confidence != EXACT):
                    unclear.add(call.caller)
                elif later.route and handlers[later.route] == before.handler:
                    kept[call.caller] = call
                else:
                    lost[call.caller] = call
            right = [c for c in lost if self.b.named(c)]
            wrong = [c for c in kept if self.b.named(c) and c not in lost and c not in unclear
                     and not self.b.reach.may(c).symbols & lost.keys()]
            wrong.sort(key=lambda c: not any(self.symbols[c].path == self.symbols[r].path for r in right))
            question = self.b.ask(
                "renamed path", "debugging", 3,
                f"On the server, `{text}` becomes `{renamed}` in this code in {self.b.short(path)}, and nothing else changes. "
                "Which of these functions now send a request that no longer reaches its handler?",
                [self.b.label(c) for c in right], [self.b.label(c) for c in wrong],
                " ".join(f"`{self.symbols[c].name}` still requests `{lost[c].url}`." for c in right[:3]),
                [self.b.at(path, line), *(self.b.at(lost[c].path, lost[c].line) for c in right[:3])],
                code=self.b.statement(path, line, changed=changed), about=[lost[c].route for c in right], multi=True, size=5 if len(right) > 1 else 4,
            )
            if question:
                yield question

    @staticmethod
    def rename(text: str) -> str | None:
        """`/api/users` becomes `/api/user`: a small slip that is easy to make."""
        parts = text.split("/")
        for index in range(len(parts) - 1, -1, -1):
            if re.fullmatch(r"[A-Za-z][\w-]*", parts[index]):
                word = parts[index]
                parts[index] = word[:-1] if word.endswith("s") and len(word) > 3 else word + "s"
                return "/".join(parts)
        return None

    def guard(self) -> Iterator[Question]:
        """Take one check away: which requests are no longer covered by it?"""
        routes = self.b.certain()
        before = {r.id: self.b.before(r) for r in routes}
        checks = dict.fromkeys(g for found in before.values() for g in found)
        sites: dict[tuple[str, int, str], None] = {}
        for check in checks:
            for route in routes:
                if check in before[route.id]:
                    sites |= {(path, line, check): None for path, line in places(route)}
                    for number, text in enumerate(self.space.lines(route.path), 1):
                        if re.match(rf"\s*[\w$]+\.use\(\s*(?:[\w$]+\.)*{re.escape(self.symbols[check].name)}\s*\)\s*;?\s*$", text):
                            sites[(route.path, number, check)] = None
        seen = set()
        for path, line, check in self.spread(list(sites)):
            changed = self.without(path, line, self.symbols[check].name)
            if not changed or changed in seen:
                continue
            seen.add(changed)
            later = Builder(self.space.with_change(path, changed))
            now = {(r.method, r.pattern): r for r in later.certain()}
            lost, kept = [], []
            for route in routes:
                same = now.get((route.method, route.pattern))
                if check not in before[route.id] or same is None:
                    continue
                if check in later.before(same):
                    kept.append(route)
                elif (maybe := later.might_run_before(same)) is not None and check not in maybe:
                    lost.append(route)
            kept.sort(key=lambda r: (r.path != path, abs(r.line - line)))
            question = self.b.ask(
                # One route on the changed line only takes reading its full path. A shared line takes the whole map.
                "removed check", "security", 2 if len(lost) == 1 and (lost[0].path, lost[0].line) == (path, line) else 3,
                f"Someone removes `{self.symbols[check].name}` from one place in {self.b.short(path)}. This is the code afterwards. "
                f"Which of these requests no longer go through `{self.symbols[check].name}`?",
                [f"`{r.method} {r.pattern}`" for r in lost], [f"`{r.method} {r.pattern}`" for r in kept],
                "The other requests have it attached somewhere else, so this change does not affect them.",
                [self.b.at(path, line), self.b.of(check), *(self.b.at(r.path, r.line) for r in lost[:3])],
                code=self.b.statement(path, line, changed=changed), about=[check, *(r.id for r in lost)], multi=True,
                size=5 if len(lost) > 1 else 4,
            )
            if question:
                yield question

    def without(self, path: str, line: int, name: str) -> str | None:
        """The file with the first use of a check taken out of the statement on a line."""
        known_as = rf"(?:[\w$]+\.)*{re.escape(name)}"
        for pattern in (
            rf"(?<=[(,\[\s]){known_as}\s*,\s*",
            rf",\s*{known_as}(?=\s*[,\])])",
            rf"\b(?:Depends|Security)\(\s*{known_as}\s*\)\s*,?\s*",
            rf"(?<=\n)[ \t]*@{known_as}\b[^\n]*(?=\n)",
            rf"^[\w$]+\.use\(\s*{known_as}\s*\)\s*;?",
        ):
            changed = self.replace(path, line, pattern, "")
            if changed:
                return changed
        return None

    def replace(self, path: str, line: int, pattern: str, new: str) -> str | None:
        """Edit the statement on a line. None if the text isn't there or the result doesn't parse."""
        source = "\n".join(self.space.lines(path))
        node = statement_at(self.b.tree(path), line)
        if node is None:
            return None
        data = source.encode()
        text = data[node.start_byte : node.end_byte].decode()
        if path.endswith(".py") and "\ndef " not in text:  # leave the body of the function alone
            text = re.split(r"(?=\n\s*(?:async )?def )", text, maxsplit=1)[0]
        elif path.endswith(".py"):
            text = re.split(r"(?=\n(?:async )?def )", text, maxsplit=1)[0]
        elif path.endswith(".java"):
            text = source.split("\n")[line - 1]
            changed = re.sub(pattern, new, text, count=1)
            lines = source.split("\n")
            return "\n".join([*lines[: line - 1], changed, *lines[line:]]) if changed != text else None
        changed = re.sub(pattern, new, text, count=1)
        if changed == text:
            return None
        result = data[: node.start_byte].decode() + changed + data[node.start_byte + len(text.encode()) :].decode()
        broken = parse(path, result).has_error and not self.b.tree(path).has_error
        return None if broken else result

    def line(self) -> Iterator[Question]:
        """One line of a function was changed. Find it."""
        reached: dict[str, None] = {}
        for route in self.b.certain():
            for start in [*self.b.guards[route.id], route.handler]:
                if start:
                    reached |= dict.fromkeys(self.b.reach.must(start, {"calls", "implements", "depends"}))
        starts = [e.dst for e in self.space.project.edges if e.kind == "event"]
        for start in starts:
            reached |= dict.fromkeys(self.b.reach.must(start, {"calls"}))
        for screen in self.b.screens.known:
            reached |= dict.fromkeys(self.b.screens.does(screen))
        made = 0
        for symbol_id in reached:
            symbol = self.symbols[symbol_id]
            if made == MOST_LINES:
                return
            if not self.b.own(symbol_id) or symbol.kind not in (*FUNCTIONS, "handler") or is_test(symbol.path) or not 5 <= symbol.end_line - symbol.line <= 40:
                continue
            question = self.changed_line(self.space, symbol_id)
            if question:
                made += 1
                yield question

    def changed_line(self, space: Workspace, symbol_id: str) -> Question | None:
        symbol = self.symbols[symbol_id]
        lines = space.lines(symbol.path)
        first, last = symbol.line, min(symbol.end_line, len(lines))
        edits = []
        code_lines = set()  # lines that hold more than a comment or part of a long string
        for leaf in leaves(self.b.tree(symbol.path)):
            row, kind = leaf.start_point[0] + 1, leaf.type
            if kind not in ("comment", "line_comment", "block_comment", "string_content", "string_fragment", "string_end"):
                code_lines.add(row)
            if not first < row <= last or leaf.end_point[0] + 1 != row or leaf.parent is None:
                continue
            swap = kind in SWAPS and leaf.parent.type in COMPARISONS
            if swap or leaf.parent.type in REMOVED.get(kind, ()):
                edits.append((row, leaf.start_point[1], leaf.end_point[1], SWAPS[kind] if swap else ""))
        for row, start, end, new in self.spread(edits):
            old = lines[row - 1]
            data = old.encode()
            tail = data[end:].decode()
            changed = data[:start].decode() + new + (tail if new else tail.lstrip())
            result = "\n".join([*lines[: row - 1], changed, *lines[row:]])
            if parse(symbol.path, result).has_error and not self.b.tree(symbol.path).has_error:
                continue
            shown = result.split("\n")[first - 1 : last]
            texts = [t.strip() for t in shown]
            others = [n for n, t in enumerate(texts, first)
                      if n != row and n in code_lines and len(t) > 12 and re.search(r"[(=]|\breturn\b", t) and texts.count(t) == 1
                      and not t.startswith(("//", "#", "*", "/*", "<", '"""')) and n != first]
            if len(others) < 3 or texts.count(changed.strip()) != 1:
                continue
            others.sort(key=lambda n: (not re.search(r"\bif\b|\breturn\b|await|[=!<>]=|&&|\|\|", lines[n - 1]), abs(n - row)))
            width = len(str(last))
            code = "\n".join(f"{n:>{width}}  {t}" for n, t in enumerate(shown, first))
            question = self.b.ask(
                "changed line", "debugging", 2,
                f"One line of {self.b.label(symbol_id)} was changed. Which one?",
                [f"Line {row}: `{changed.strip()}`"], [f"Line {n}: `{lines[n - 1].strip()}`" for n in others],
                f"In your project, line {row} is `{old.strip()}`.", [Evidence(symbol.path, row, old.strip())],
                code=code, about=[symbol_id],
            )
            return question
        return None
