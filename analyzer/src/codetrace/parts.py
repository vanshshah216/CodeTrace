"""Quiz questions about pages, tables, effects, replies, settings and packages.

Many projects have few requests of their own: their pages read a hosted database directly. These questions need no request.
The rule is the same as in questions.py: a right option is proven, and a wrong one is ruled out.
"""

from __future__ import annotations

import hashlib
import re
import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Iterator

from tree_sitter import Node

from .discover import is_test
from .model import EXACT
from .open_questions import without_comments
from .questions import FUNCTIONS, Builder, Evidence, Question
from .reach import MIGHT_CHANGE
from .screens import _text
from .syntax import inside, parse

PER_KIND = 12
SAME_ANSWER = 2  # questions of one kind with the same right answer
NOTHING = "None of these"
SCRIPTS = ("javascript", "typescript")

# --- settings and packages, also for the explanation of the whole project ---
SETTING = re.compile(
    r"process\.env\.([A-Z][A-Z0-9_]+)\b|process\.env\[\s*[\"'](\w+)[\"']|import\.meta\.env\.([A-Z][A-Z0-9_]+)\b"
    r"|os\.environ(?:\.get\(|\[)\s*[\"'](\w+)[\"']|os\.getenv\(\s*[\"'](\w+)[\"']|@Value\(\s*[\"']\$\{([\w.-]+)")
UNPACKED = re.compile(r"\{([^{}]+)\}\s*=\s*process\.env\b")
GIVEN = {"NODE_ENV", "DEV", "PROD", "MODE", "SSR", "BASE_URL", "PUBLIC_URL", "CI", "VERCEL", "VERCEL_ENV", "VERCEL_URL", "HOME", "PATH"}  # nobody sets these
NODE = {"assert", "buffer", "child_process", "cluster", "crypto", "dns", "events", "fs", "http", "http2", "https", "net", "os", "path", "perf_hooks",
        "process", "querystring", "readline", "stream", "string_decoder", "timers", "tls", "tty", "url", "util", "v8", "vm", "worker_threads", "zlib"}

# --- effects of React ---
EFFECTS = {"useEffect", "useLayoutEffect"}
FUNCTION_NODES = {"function_declaration", "arrow_function", "function_expression", "method_definition"}
OUTSIDE = re.compile(r"^(?:React\.)?use(?:Params|SearchParams|Pathname|Location|Router|Navigate|History|Dispatch|Match|RouteMatch|Selector|Context|Ref|Session)\b")
STATE = re.compile(r"^(?:React\.)?useState\b")

# --- replies ---
JS_REPLY = re.compile(r"\.status\(\s*(\d{3})\s*\)\s*\.\s*(?:json|send|end|render|sendFile)\b|\bsendStatus\(\s*(\d{3})\s*\)"
                      r"|Response(?:\.json)?\((?:[^;]*?)\bstatus:\s*(\d{3})\b", re.DOTALL)
PY_REPLY = re.compile(r"\bHTTPException\(\s*(?:status_code\s*=\s*)?(?:status\.HTTP_)?(\d{3})|\babort\(\s*(\d{3})|\breturn\b[^\n]*,\s*(\d{3})\s*$", re.MULTILINE)
OWN_ERRORS = re.compile(r"exception_handler\(|errorhandler\(|HTTPException\s*\)\s*:")  # they can turn one status into another
DECIDES = {"if_statement", "ternary_expression", "conditional_expression", "for_statement", "for_in_statement", "while_statement", "try_statement",
           "switch_statement", "match_statement", *FUNCTION_NODES, "function_definition", "lambda"}
MEANING = {
    "200": "all went well", "201": "something was created", "204": "done, nothing to send back", "301": "moved", "302": "found elsewhere",
    "400": "the request is wrong", "401": "not logged in", "403": "not allowed", "404": "not found", "405": "wrong method", "409": "in conflict with what exists",
    "410": "gone", "413": "too large", "415": "wrong kind of file", "422": "a value is not valid", "429": "too many requests",
    "500": "the server failed", "501": "not built yet", "502": "another server failed", "503": "not available right now",
}
USUAL = ("400", "401", "403", "404", "409", "422", "429", "500", "503")


class Parts:
    def __init__(self, builder: Builder):
        self.b, self.space, self.symbols, self.reach = builder, builder.space, builder.symbols, builder.reach
        self.screens = builder.screens
        self._code: dict[str, str] = {}
        self._functions: dict[str, list] = defaultdict(list)
        for symbol in self.symbols.values():
            if symbol.kind in (*FUNCTIONS, "handler"):
                self._functions[symbol.path].append(symbol)

    def build(self) -> list[Question]:
        kinds: tuple[Callable[[], Iterator[Question | None]], ...] = (
            self.pages, self.page_data, self.page_requests, self.tables, self.components, self.effects, self.replies, self.missing_settings,
            self.replaced_packages)
        found = []
        for kind in kinds:
            made, same = {q.id: q for q in kind() if q}, Counter()
            for question in sorted(made.values(), key=lambda q: _mixed(q.id)):
                right = frozenset(question.options[i] for i in question.answer) - {NOTHING}
                same[right] += 1
                # Five tables that only one page uses would be the same question five times.
                if (not right or same[right] <= SAME_ANSWER) and sum(q.kind == question.kind for q in found) < PER_KIND:
                    found.append(question)
        return found

    # --- helpers --------------------------------------------------------

    def code(self, path: str) -> str:
        """The file without comments. Every other character stays where it is."""
        if path not in self._code:
            self._code[path] = "\n".join(without_comments(self.b.tree(path), self.space.lines(path)))
        return self._code[path]

    def files(self) -> list[str]:
        return [p for p in self.space.files if not is_test(p) and p not in self.b.ready_made]

    def around(self, path: str, line: int) -> str | None:
        """The innermost function that a line belongs to."""
        fitting = [s for s in self._functions[path] if s.line <= line <= s.end_line]
        return min(fitting, key=lambda s: s.end_line - s.line).id if fitting else None

    def settings(self) -> dict[str, dict[str, Evidence]]:
        """What the project reads from its environment: name -> file -> first line."""
        found: dict[str, dict[str, Evidence]] = defaultdict(dict)
        for path in self.files():
            code = self.code(path)
            for match in SETTING.finditer(code):
                name = next(g for g in match.groups() if g)
                found[name].setdefault(path, self.b.at(path, code.count("\n", 0, match.start()) + 1))
            for match in UNPACKED.finditer(code):
                for name in re.findall(r"(?:^|,)\s*([A-Z][A-Z0-9_]+)\b", match.group(1)):
                    found[name].setdefault(path, self.b.at(path, code.count("\n", 0, match.end()) + 1))
        return {name: places for name, places in sorted(found.items()) if name not in GIVEN}

    def packages(self) -> dict[str, dict[str, Evidence]]:
        """The packages that somebody else wrote: name -> file -> the line that imports it."""
        manifests = " ".join(text for path, text in self.space.configs.items() if path.endswith("package.json"))
        folders = {part for path in self.space.files for part in (*path.split("/")[:-1], path.rsplit("/", 1)[-1].removesuffix(".py"))}
        found: dict[str, dict[str, Evidence]] = defaultdict(dict)
        for path in self.files():
            facts = self.space.files[path]
            for used in sorted(facts.imports.values(), key=lambda i: i.line):
                module = used.module
                if facts.language in SCRIPTS:
                    if module.startswith((".", "/", "@/", "~", "#", "node:")) or self.space.resolver.find_js(path, module):
                        continue
                    name = "/".join(module.split("/")[: 2 if module.startswith("@") else 1])
                    if name in NODE or (manifests and f'"{name}"' not in manifests):
                        continue
                elif facts.language == "python":
                    name = module.split(".")[0]
                    if not name or name in sys.stdlib_module_names or name in folders:
                        continue
                else:
                    continue
                found[name].setdefault(path, self.b.at(path, used.line))
        return dict(sorted(found.items()))

    # --- pages ----------------------------------------------------------

    def pages(self) -> Iterator[Question | None]:
        """Which component shows this address?"""
        known = self.screens.known
        for screen in known:
            name = self.symbols[screen.component].name
            shown = [self.symbols[e.dst].name for e in self.screens.shows(screen)][:1]
            near = sorted((s for s in known if s is not screen), key=lambda s: (s.address.split("/")[1] != screen.address.split("/")[1], _mixed(s.id + screen.id)))
            others = [n for n in (self.symbols[s.component].name for s in near) if n != name]
            declared = "The file's place in the folders decides the address." if screen.path == self.symbols[screen.component].path else f"The address is declared at {self.b.short(screen.path)}:{screen.line}."
            yield self.b.ask(
                "page", "architecture", 1, f"Somebody opens `{screen.example}`. Which component shows this page?",
                [f"`{name}`"], [f"`{n}`" for n in dict.fromkeys([*others[:2], *shown, *others[2:]])],
                f"`{name}` in {self.symbols[screen.component].path} shows `{screen.address}`. {declared}",
                [self.b.at(screen.path, screen.line), self.b.of(screen.component)], about=[screen.id, screen.component])

    def page_data(self) -> Iterator[Question | None]:
        """Which pages use this table?"""
        uses: dict[str, dict[str, tuple]] = defaultdict(dict)
        for screen in self.screens.known:
            for op, chain in self.screens.data(screen):
                uses[op.target].setdefault(screen.id, (screen, op, chain))
        for target, found in uses.items():
            yield self._pages(
                "page data", "data", f"Which of these pages use `{target}` from the database, without a request to your own server?", found.values(),
                lambda symbols, target=target: any(o.target in (target, None) for s in symbols for o in self.reach.operations[s]), f"table: {target}",
                word=target)

    def page_requests(self) -> Iterator[Question | None]:
        """Which pages can send this request?"""
        uses: dict[str, dict[str, tuple]] = defaultdict(dict)
        for screen in self.screens.known:
            for call, chain in self.screens.sends(screen):
                if call.confidence == EXACT:
                    uses[call.route].setdefault(screen.id, (screen, call, chain))
        routes = {r.id: r for r in self.b.certain()}
        by_caller = defaultdict(list)
        for call in self.b.calls:
            by_caller[call.caller].append(call)
        for route, found in uses.items():
            if route in routes:
                yield self._pages(
                    "page request", "architecture", f"From which of these pages can `{routes[route].method} {routes[route].pattern}` be sent?", found.values(),
                    lambda symbols, route=route: any(c.route == route or c.confidence != EXACT and not self.b.goes_elsewhere(c) for s in symbols for c in by_caller[s]),
                    route)

    def _pages(self, kind: str, skill: str, prompt: str, found: Iterable[tuple], might: Callable, about: str, word: str = "") -> Question | None:
        found = list(found)
        if len(found) > 3:
            return None
        inside_ = {screen.id for screen, *_ in found}
        wrong = []
        folders = {screen.address.split("/")[1] for screen, *_ in found}
        for screen in sorted(self.screens.known, key=lambda s: (s.address.split("/")[1] not in folders, _mixed(s.id + about))):
            if screen.id in inside_:
                continue
            may = self.reach.may(screen.component)
            if may.opaque or might(may.symbols | self.reach.around_requests(screen.component)) or word and word in may.words:
                continue
            wrong.append(f"`{screen.address}`")
        # `/books` as the only address with this word would give the table `book_tags` away.
        hints = [w.rstrip("s") for w in re.findall(r"[a-z]{4,}", word.lower())]
        if any(h in screen.address.lower() for screen, *_ in found for h in hints) and not any(h in w.lower() for w in wrong[:1] for h in hints):
            return None
        ways = []
        for screen, last, chain in found:
            names = [self.symbols[screen.component].name, *(self.symbols[e.dst].name for e in chain)]
            ways.append(f"`{screen.address}`: " + " → ".join(f"`{n}`" for n in names) + f", at {self.b.short(last.path)}:{last.line}.")
        return self.b.ask(
            kind, skill, 2, prompt, [f"`{screen.address}`" for screen, *_ in found], wrong, " ".join(ways),
            [e for screen, last, chain in found for e in (self.b.at(last.path, last.line), *map(self.b.step, chain))],
            about=[about, *(x for screen, *_ in found for x in (screen.id, screen.component))], multi=True, size=5)

    def components(self) -> Iterator[Question | None]:
        """If this component needs something new, who has to give it?"""
        shown: dict[str, dict[str, object]] = defaultdict(dict)
        for edge in self.space.project.edges:
            if edge.kind == "renders" and edge.confidence == EXACT and self.b.named(edge.dst) and self.b.own(edge.dst) and self.b.named(edge.src):
                shown[edge.dst].setdefault(edge.src, edge)
        pages = {s.component for s in self.screens.known}
        everyone = [*dict.fromkeys(e for users in shown.values() for e in users), *pages]
        for component, users in shown.items():
            if not 1 <= len(users) <= 3 or component in users or component in pages:
                continue
            outside = [c for c in dict.fromkeys(everyone) if c not in users and c != component and self.b.own(c) and not self.b._mentions(c, component)]
            outside.sort(key=lambda c: (c not in shown, _mixed(c + component)))
            name = self.symbols[component].name
            yield self.b.ask(
                "component", "change", 1 if len(users) == 1 else 2,
                f"The component {self.b.label(component)} gets a new required property. Which of these show it directly, so they have to pass it?",
                [self.b.label(c) for c in users], [self.b.label(c) for c in outside], f"`<{name}` stands in their code.",
                [self.b.of(component), *(self.b.step(e) for e in users.values())], about=[component, *users], multi=True, size=5)

    # --- data -----------------------------------------------------------

    def tables(self) -> Iterator[Question | None]:
        """Which functions have to change with this table?"""
        users: dict[str, dict[str, object]] = defaultdict(dict)
        working: dict[str, None] = {}
        for op in self.space.project.db_ops:
            if self.b.named(op.caller) and self.b.own(op.caller):
                working[op.caller] = None
                if op.target and op.api != "MyBatis":  # there, the target is a class with queries and no table
                    users[op.target].setdefault(op.caller, op)
        for target, found in users.items():
            if not 1 <= len(found) <= 3 or any(o.target == target and o.caller not in found for o in self.space.project.db_ops if not is_test(o.path)):
                continue
            stem = re.sub(r"(ies|s|y)$", "", target.lower().rsplit(".", 1)[-1].replace("_", ""))
            homes = {self.symbols[f].path for f in found}
            outside = [
                f for f in working if f not in found and stem not in self.reach.text(f).lower().replace("_", "")
                and all(o.target for o in self.reach.operations[f]) and not any(
                    MIGHT_CHANGE.match(u.text.rsplit(".", 1)[-1]) and u.reason != "external" and (u.caller, u.text) not in self.space.understood
                    for u in self.reach.unresolved[f])]
            outside.sort(key=lambda f: (self.symbols[f].path not in homes, _mixed(f + target)))
            verbs = {"read": "reads", "write": "changes", "delete": "deletes from"}
            yield self.b.ask(
                "table", "data", 1 if len(found) == 1 else 2,
                f"You change how `{target}` is stored in the database. Which of these functions use it directly, so you have to check them?",
                [self.b.label(f) for f in found], [self.b.label(f) for f in outside],
                " ".join(f"`{self.symbols[f].name}` {verbs.get(o.action, 'uses')} it at {self.b.short(o.path)}:{o.line}." for f, o in found.items()),
                [self.b.at(o.path, o.line) for o in found.values()], about=[f"table: {target}", *found], multi=True, size=5)

    # --- effects --------------------------------------------------------

    def effects(self) -> Iterator[Question | None]:
        """When does this effect run again?"""
        once = 0
        for path in self.files():
            if self.space.files[path].language not in SCRIPTS or "Effect(" not in self.code(path):
                continue
            for node in inside(parse(path, self.code(path))):
                if node.type != "call_expression" or _text(node.child_by_field_name("function")).removeprefix("React.") not in EFFECTS:
                    continue
                given = node.child_by_field_name("arguments").named_children
                if len(given) == 2 and given[1].type == "array" and (question := self._effect(path, node, given[1])):
                    once += question.level == 1  # an empty list is always the same question, so a few of them are enough
                    if question.level > 1 or once <= 2:
                        yield question

    def _effect(self, path: str, node: Node, listed: Node) -> Question | None:
        component = self.around(path, node.start_point[0] + 1)
        owner = node.parent
        while owner is not None and owner.type not in FUNCTION_NODES:
            owner = owner.parent
        if not self.b.named(component) or owner is None or owner.start_point[0] + 1 > self.symbols[component].line + 1:
            return None
        states, unclear = _values(owner)
        right = []
        for item in listed.named_children:
            root = item
            while root.type in ("member_expression", "optional_chain", "non_null_expression") and root.named_children:
                root = root.named_children[0]
            name = _text(root)
            if root.type != "identifier" or name in unclear or (root is not item and name in states):
                return None  # it is computed from something else, so what changes it is not certain
            right.append(" ".join(_text(item).split()))
        wrong = [s for s in states if s not in right]
        if not wrong or len(right) > 3 or len(states) + len(right) < 2:
            return None
        first, last = node.start_point[0], node.end_point[0]
        text = _text(node)
        begin = len(text.encode()) - (node.end_byte - listed.start_byte)
        hidden = text.encode()[:begin].decode() + "[ ? ]" + text.encode()[begin + listed.end_byte - listed.start_byte :].decode()
        lines = [line for line in hidden.split("\n") if line.strip()]
        if len(lines) > 24 or len(lines) < 2:
            return None
        indent = min((len(x) - len(x.lstrip()) for x in lines[1:]), default=0)
        code = "\n".join([lines[0], *(x[indent:] for x in lines[1:])])
        shown = f"[{', '.join(right)}]"
        why = (f"The list at the end of the effect is `{shown}`. React compares these values after each change and runs the effect only if one is different."
               if right else "The list at the end is empty, so the effect runs once, when the component appears.")
        return self.b.ask(
            "effect", "debugging", 2 if right else 1, f"This effect belongs to {self.b.label(component)}. Which of these make it run again when they change?",
            [f"`{r}`" for r in right] or [NOTHING], [f"`{w}`" for w in sorted(wrong, key=lambda w: _mixed(w + code))][: 4 if right else 3] + ([NOTHING] if right and len(wrong) < 2 else []),
            why, [self.b.at(path, last + 1), self.b.at(path, first + 1)], code=code, about=[component], multi=True, size=min(5, len(right) + 3))

    # --- replies --------------------------------------------------------

    def replies(self) -> Iterator[Question | None]:
        """Which status does the client get if this is true?"""
        changed = any(OWN_ERRORS.search(self.code(p)) for p in self.files() if p.endswith(".py"))
        routes: dict[str, str] = {}
        for route in self.b.certain():
            for function in (*([route.handler] if route.handler else []), *self.b.guards[route.id]):
                routes.setdefault(function, route.id)
        found = []
        for path in dict.fromkeys(self.symbols[f].path for f in routes if self.symbols[f].path in self.space.files):
            python = path.endswith(".py")
            if path.endswith(".java") or python and changed:
                continue
            checks = [(self.around(path, n.start_point[0] + 1), n) for n in inside(parse(path, self.code(path))) if n.type in ("if_statement", "elif_clause")]
            same = Counter((f, _condition(n)) for f, n in checks)
            for function, node in checks:
                condition, body = _condition(node), node.child_by_field_name("consequence")
                if function not in routes or body is None or same[function, condition] > 1 or not 0 < len(condition) <= 110:
                    continue
                statuses = [next(g for g in m.groups() if g) for m in (PY_REPLY if python else JS_REPLY).finditer(_text(body))]
                if len(statuses) == 1 and statuses[0] in MEANING and not any(n.type in DECIDES for n in inside(body)):
                    row = body.start_point[0] + 1 + next(i for i, line in enumerate(_text(body).split("\n")) if statuses[0] in line)
                    found.append((function, condition, statuses[0], python, path, node.start_point[0] + 1, row))
        used = [status for *_, status, _, _, _, _ in found]
        for function, condition, status, python, path, line, row in found:
            others = sorted({s for s in (*used, *USUAL) if s != status}, key=lambda s: (s not in used, _mixed(s + function + condition)))
            yield self.b.ask(
                "reply", "api", 2, f"{self.b.label(function)[:1].upper()}{self.b.label(function)[1:]} gets to this check, and it is true. Which status does the client get?",
                [f"{status} ({MEANING[status]})"], [f"{s} ({MEANING[s]})" for s in others],
                f"The code answers with {status} there. It means: {MEANING[status]}.", [self.b.at(path, row), self.b.at(path, line)],
                code=f"if {condition}:\n    ..." if python else f"if ({condition}) {{\n  ...\n}}", about=[routes[function], function])

    # --- settings and packages ------------------------------------------

    def missing_settings(self) -> Iterator[Question | None]:
        """Which files read this setting?"""
        settings = self.settings()
        together: dict[tuple[str, ...], list[str]] = defaultdict(list)
        for name, places in settings.items():
            together[tuple(sorted(places))].append(name)
        readers = [p for places in settings.values() for p in places]
        for places, names in together.items():
            name = names[0]
            others = [p for p in self.files() if not any(n in self.code(p) for n in names)]
            others.sort(key=lambda p: (p not in readers, -_near(p, places), _mixed(p + name)))
            if len(places) <= 3:
                yield self.b.ask(
                    "setting", "architecture", 2, f"On a new server, somebody forgets the setting `{name}`. Which of these files read it?",
                    [f"`{p}`" for p in places], [f"`{p}`" for p in others], f"`{name}` is read at {', '.join(f'{self.b.short(p)}:{settings[name][p].line}' for p in places)}. It comes from outside the code, so it can differ on each server.",
                    [settings[name][p] for p in places], about=[f"setting: {n}" for n in names], multi=True, size=5)

    def replaced_packages(self) -> Iterator[Question | None]:
        """Which files change if this package is replaced?"""
        for name, places in self.packages().items():
            if len(places) > 3:
                continue
            word = name.split("/")[-1]
            others = [p for p in self.files() if word not in self.code(p) and self.space.files[p].language == self.space.files[next(iter(places))].language]
            others.sort(key=lambda p: (-_near(p, places), _mixed(p + name)))
            yield self.b.ask(
                "package", "change", 1, f"You replace the package `{name}` with another one. Which of these files import it, so they have to change?",
                [f"`{p}`" for p in places], [f"`{p}`" for p in others], f"The import stands at {', '.join(f'{self.b.short(p)}:{e.line}' for p, e in places.items())}.",
                list(places.values()), about=[f"package: {name}"], multi=True, size=5)


def _values(function: Node) -> tuple[list[str], set[str]]:
    """The names in a component: its state, and what is computed from other values."""
    states: list[str] = []
    rest: dict[str, str] = {}
    body = function.child_by_field_name("body")
    for statement in body.named_children if body is not None else ():
        for one in statement.named_children if statement.type in ("lexical_declaration", "variable_declaration") else ():
            target, value = one.child_by_field_name("name"), one.child_by_field_name("value")
            if one.type != "variable_declarator" or target is None:
                continue
            names = [_text(n) for n in inside(target) if n.type in ("identifier", "shorthand_property_identifier_pattern")]
            if STATE.match(_text(value)) and target.type == "array_pattern" and names:
                states.append(names[0])  # the function that sets it is always the same one
            else:
                rest |= dict.fromkeys(names, _text(value))
        if statement.type == "function_declaration":
            rest[_text(statement.child_by_field_name("name"))] = "function"
    words = set(states)
    return states, {n for n, value in rest.items() if not OUTSIDE.match(value) or words & set(re.findall(r"[\w$]+", value))}


def _condition(node: Node) -> str:
    text = " ".join(_text(node.child_by_field_name("condition")).split())
    return text[1:-1].strip() if text.startswith("(") and node.type == "if_statement" and node.child_by_field_name("condition").type == "parenthesized_expression" else text


def _near(path: str, places: Iterable[str]) -> int:
    """How many folders a file shares with one of the others. An option from the other end of the project is too easy."""
    return max(next((i for i, (a, b) in enumerate(zip(path.split("/"), p.split("/"), strict=False)) if a != b), 9) for p in places)


def _mixed(text: str) -> str:
    """A fixed but mixed order, so that the first file doesn't get every place."""
    return hashlib.sha256(text.encode()).hexdigest()

