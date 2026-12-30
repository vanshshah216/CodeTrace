"""Questions about a project, with answers computed from its code. No AI is involved.

Every option is checked: the right ones against proven links, the wrong ones against
everything that might happen (see reach.py). A question that can't meet both is dropped.
"""

from __future__ import annotations

import hashlib
import random
import re
from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass, field

from tree_sitter import Node

from .analyze import Workspace
from .discover import is_test, ready_made
from .matching import IN_ORDER, candidates, choose, example, places
from .model import EXACT, Edge, HttpCall, Route
from .reach import RUNS, UNCLEAR_WRITES, Reach
from .screens import Screens
from .syntax import is_conditional, parse, statement_at
from .urls import LOCAL_HOST, PARAM, join, matches, segments, split_host

FUNCTIONS = ("function", "method")
WRITES = ("write", "delete")


@dataclass
class Evidence:
    path: str
    line: int
    text: str


@dataclass
class Question:
    kind: str
    skill: str  # architecture, api, security, data, change, debugging
    level: int  # 1 easy, 2 medium, 3 hard
    type: str  # single, multi, order
    prompt: str
    options: list[str]
    answer: list[int]  # positions in `options`; for `order`, the right sequence
    explanation: str
    evidence: list[Evidence]
    code: str = ""  # shown with the question
    about: list[str] = field(default_factory=list)  # routes and functions it covers
    id: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> Question:
        return cls(**{**data, "evidence": [Evidence(**e) for e in data["evidence"]]})


class Builder:
    def __init__(self, space: Workspace):
        self.space, self.project, self.reach = space, space.project, Reach(space)
        self.symbols = self.project.symbols
        self.ready_made = ready_made(space.files)
        self.screens = Screens(self)
        self._certain: list[Route] | None = None
        self._trees: dict[str, Node] = {}
        self._known_names: dict[str, set[str]] = {}
        self.routes = [r for r in self.project.routes if not is_test(r.path)]
        self.calls = [c for c in self.project.http_calls if not is_test(c.path)]
        self.guards: dict[str, list[str]] = defaultdict(list)
        for edge in self.project.edges:
            if edge.kind == "middleware":
                self.guards[edge.src].append(edge.dst)

    def build(self) -> list[Question]:
        kinds = (self.handlers, self.full_paths, self.matching, self.checks, self.requests, self.changes, self.callers, self.sequences)
        found = [q for kind in kinds for q in kind()]
        return list({q.id: q for q in found}.values())

    # --- helpers --------------------------------------------------------

    def label(self, symbol_id: str) -> str:
        symbol = self.symbols[symbol_id]
        if not self.named(symbol_id):
            route = next((r for r in self.routes if r.handler == symbol_id), None)
            if route:
                return f"the handler of `{route.method} {route.pattern}`"
        name = re.sub(r"#\d+", "", symbol_id.split("::", 1)[1])
        return f"`{name}` in {self.short(symbol.path)}"

    def short(self, path: str) -> str:
        """The shortest ending of a path that no other file shares."""
        parts = path.split("/")
        for size in range(1, len(parts)):
            ending = "/".join(parts[-size:])
            if sum(1 for p in self.space.files if p == ending or p.endswith("/" + ending)) == 1:
                return ending
        return path

    def named(self, symbol_id: str | None) -> bool:
        """A function the user would recognise by name."""
        symbol = self.symbols.get(symbol_id or "")
        return bool(symbol) and symbol.kind in FUNCTIONS and symbol.name != "default" and not is_test(symbol.path)

    def own(self, symbol_id: str) -> bool:
        """Written for this project, and not a ready-made part that was copied into it."""
        return self.symbols[symbol_id].path not in self.ready_made

    def statement(self, path: str, line: int, limit: int = 8, changed: str | None = None) -> str:
        """The whole statement on a line, so a chained or decorated route is shown in full."""
        lines = changed.split("\n") if changed else self.space.lines(path)
        node = statement_at(parse(path, changed) if changed else self.tree(path), line)
        if node is None:
            return lines[line - 1].strip()
        first, last = node.start_point[0], node.end_point[0]
        if path.endswith(".py"):
            last = next((n for n in range(first, last + 1) if lines[n].lstrip().startswith(("def ", "async def "))), last)
        if path.endswith(".java"):
            first = line - 1
            last = first
        shown = lines[first : min(last, first + limit - 1) + 1]
        indent = min((len(x) - len(x.lstrip()) for x in shown if x.strip()), default=0)
        return "\n".join(x[indent:] for x in shown) + ("\n..." if last - first >= limit else "")

    def at(self, path: str, line: int) -> Evidence:
        lines = self.space.safe_lines(path)
        return Evidence(path, line, lines[line - 1].strip()[:160] if 0 < line <= len(lines) else "")

    def of(self, symbol_id: str) -> Evidence:
        symbol = self.symbols[symbol_id]
        return self.at(symbol.path, symbol.line)

    def step(self, edge: Edge) -> Evidence:
        return self.at(edge.path, edge.line)

    def ask(self, kind: str, skill: str, level: int, prompt: str, right: Iterable[str], wrong: Iterable[str],
            explanation: str, evidence: list[Evidence], *, code: str = "", about: Iterable[str] = (),
            multi: bool = False, size: int = 4) -> Question | None:
        """Mix right and wrong options. None if there are too few to make a fair question."""
        right = list(dict.fromkeys(right))
        wrong = [w for w in dict.fromkeys(wrong) if w not in right]
        key = hashlib.sha256("|".join([kind, prompt, code, *sorted(right)]).encode()).hexdigest()[:12]
        chosen = random.Random(key)  # the same project always gives the same question
        right = right[: size - 1]
        wrong = wrong[: size - len(right)]
        if not right or len(wrong) < 2:
            return None
        options = right + wrong
        chosen.shuffle(options)
        answer = sorted(options.index(r) for r in right)
        evidence = list({(e.path, e.line): e for e in evidence}.values())
        return Question(kind, skill, level, "multi" if multi else "single", prompt, options, answer, explanation,
                        evidence, code, list(about), key)

    def certain(self) -> list[Route]:
        """Routes whose full path is proven, and that really get the requests sent to that path."""
        if self._certain is None:
            self._certain = []
            for route in self.routes:
                method = "GET" if route.method == "ANY" else route.method
                if (
                    route.confidence == EXACT
                    and choose(self.routes, method, example(route.pattern, "~")) is route
                    and not any(is_conditional(self.tree(path), line) for path, line in places(route))
                ):
                    self._certain.append(route)
        return self._certain

    def tree(self, path: str) -> Node:
        if path not in self._trees:
            self._trees[path] = parse(path, "\n".join(self.space.lines(path)))
        return self._trees[path]

    # --- questions ------------------------------------------------------

    def handlers(self) -> Iterator[Question]:
        """Which function handles this route?"""
        routes = list(self.certain())
        for route in routes:
            if not self.named(route.handler):
                continue
            home = self.symbols[route.handler].path
            others = [r.handler for r in routes if self.named(r.handler) and r.handler != route.handler]
            others.sort(key=lambda h: (self.symbols[h].path != home, abs(self.symbols[h].line - self.symbols[route.handler].line)))
            question = self.ask(
                "handler", "api", 1, f"Which function handles `{route.method} {route.pattern}`?",
                [self.label(route.handler)], [self.label(h) for h in others],
                f"The route is declared at {route.path}:{route.line} and names `{self.symbols[route.handler].name}` as its handler.",
                [self.at(route.path, route.line), self.of(route.handler)], about=[route.id, route.handler],
            )
            if question:
                yield question

    def full_paths(self) -> Iterator[Question]:
        """A route is written in one file and mounted in another: what does a client request?"""
        placed: dict[tuple[str, int, str], set[str]] = defaultdict(set)
        for route in self.routes:
            placed[(route.path, route.line, route.method)].add(route.pattern)
        prefixes = list(dict.fromkeys(
            r.pattern.removesuffix(join(r.own)) for r in self.routes if r.pattern.endswith(join(r.own)) and join(r.own) != "/"
        ))
        for route in self.certain():
            own = join(route.own)
            real = placed[(route.path, route.line, route.method)]
            if own == route.pattern or len(real) != 1 or route.framework == "next":
                continue
            prefix = route.pattern.removesuffix(own) if own != "/" else route.pattern
            parts = [p for p in prefix.split("/") if p]
            wrong = [own, join(*parts[1:], own), join(*parts[:-1], own), *(join(p, own) for p in prefixes)]
            taken = {tuple(segments(p)) for p in real}
            wrong = [w for w in wrong if tuple(segments(w)) not in taken and w != "/"]
            where = [self.at(path, line) for path, line, _ in route.mounts]
            source = "where it is registered"
            if route.framework == "spring":
                source = "by the class" + (" and the application's settings" if self.space.resolver.spring_prefix(route.path)[0] else "")
            question = self.ask(
                "full path", "architecture", 2,
                f"{self.short(route.path)} declares this route. What is the full path of its `{route.method}` handler on the server?",
                [f"`{route.pattern}`"], [f"`{w}`" for w in wrong],
                (f"The route itself only says `{route.own}`." if route.own.strip("/") else "The route itself adds nothing to the path.")
                + f" `{prefix}` is added {source}.",
                [self.at(route.path, route.line), *where], code=self.statement(route.path, route.line), about=[route.id],
            )
            if question:
                yield question

    def matching(self) -> Iterator[Question]:
        """Two routes fit this URL: which one gets the request?"""
        for route in self.certain():
            method = "GET" if route.method == "ANY" else route.method
            url = example(route.pattern, "42")
            fitting = candidates(self.routes, method, url)
            if len(fitting) < 2 or PARAM in segments(route.pattern) or choose(self.routes, method, url) is not route:
                continue
            losers = [r for r in fitting if r is not route]
            others = [r for r in self.certain() if r.path == route.path and r not in fitting]
            if route.framework in IN_ORDER:
                why = (f"{route.framework.title().replace('api', 'API')} tries routes in the order they are registered, and "
                       f"`{route.pattern}` (line {route.line}) comes before `{losers[0].pattern}` (line {losers[0].line}).")
            else:
                why = f"A fixed path is preferred to a parameter, so `{route.pattern}` wins over `{losers[0].pattern}`."
            question = self.ask(
                "matching", "api", 2, f"A client sends `{method} {url}`. Which route gets the request?",
                [f"`{route.method} {route.pattern}`"], [f"`{r.method} {r.pattern}`" for r in [*losers, *others]], why,
                [self.at(route.path, route.line), *(self.at(r.path, r.line) for r in losers)], about=[route.id],
            )
            if question:
                yield question

    def before(self, route: Route) -> dict[str, list[Edge]]:
        """The project functions proven to run before a handler."""
        found: dict[str, list[Edge]] = {g: [] for g in self.guards[route.id]}
        if route.framework == "fastapi" and route.handler:
            for start in [route.handler, *self.guards[route.id]]:
                found |= {s: chain for s, chain in self.reach.must(start, {"depends"}).items() if s != start}
        return {s: chain for s, chain in found.items() if self.symbols[s].kind in (*FUNCTIONS, "class")}

    def might_run_before(self, route: Route) -> set[str] | None:
        """Every project function that could run before a handler, or None if that can't be known."""
        if route.gaps or not route.handler or route.framework not in ("express", "flask", "fastapi"):
            return None
        starts = list(self.guards[route.id])
        if route.framework == "fastapi":
            everything = {s for start in [route.handler, *starts] for s in self.reach.must(start, {"depends"})}
            if any(self._hidden_dependency(s) for s in everything):
                return None
            starts += everything - {route.handler}
        found: set[str] = set()
        for start in starts:
            may = self.reach.may(start)
            if may.opaque:
                return None
            found |= may.symbols
        return found

    def _hidden_dependency(self, symbol_id: str) -> bool:
        """FastAPI: `Depends(make_checker("admin"))` runs a function that isn't named anywhere."""
        symbol = self.symbols[symbol_id]
        facts = self.space.files[symbol.path]
        followed = [c for c in facts.calls if c.caller == symbol_id and c.kind == "depends"]
        known = [c for c in followed if (t := self.space.resolver.resolve(c)) and t.kind in ("symbol", "external")]
        return len(re.findall(r"\b(?:Depends|Security)\s*\(", self.reach.text(symbol_id))) != len(known)

    def checks(self) -> Iterator[Question]:
        """Which of the project's own functions run before the handler?"""
        possible = {r.id: self.might_run_before(r) for r in self.certain()}
        routes = [r for r in self.certain() if possible[r.id] is not None]
        everyone = list(dict.fromkeys(g for r in routes for g in self.before(r)))
        if not everyone:
            return
        nothing = "None of these"
        for route in routes:
            first, maybe = self.before(route), possible[route.id]
            others = [r.handler for r in routes if self.named(r.handler) and r.handler not in maybe and r.handler != route.handler]
            others.sort(key=lambda h: self.symbols[h].path != self.symbols[route.handler].path)
            wrong = [self.label(s) for s in [*(g for g in everyone if g not in maybe), *others]]
            if first:
                right, wrong = [self.label(s) for s in first], [*wrong[:2], nothing]
                names = ", ".join(f"`{self.symbols[s].name}`" for s in first)
                explanation = f"{names} {'is' if len(first) == 1 else 'are'} attached to this route, so the handler only runs after."
            else:
                right, explanation = [nothing], (
                    "No function from this project is attached to this route, so any access check would have to be inside "
                    "the handler itself or come from a library.")
            question = self.ask(
                "checks", "security", 2,
                f"Which of these functions from your project does `{route.method} {route.pattern}` go through before its handler?",
                right, wrong, explanation,
                [self.at(route.path, route.line), *(self.at(p, n) for p, n, _ in route.mounts),
                 *(self.step(e) for chain in first.values() for e in chain), *map(self.of, first)],
                about=[route.id, *first], multi=True, size=max(4, len(right) + 2),
            )
            if question and len(first) <= 3:
                yield question

    def requests(self) -> Iterator[Question]:
        """Which request does this click handler send?"""
        by_caller: dict[str, list[HttpCall]] = defaultdict(list)
        for call in self.calls:
            by_caller[call.caller].append(call)
        starts = dict.fromkeys(
            e.dst for e in self.project.edges
            if e.kind == "event" and self.named(e.dst) and self.symbols[e.dst].kind == "function"
        )
        routes = {r.id: r for r in self.certain()}
        for start in starts:
            reached = self.reach.must(start, {"calls"})
            sent = [(c, chain) for s, chain in reached.items() for c in by_caller[s]]
            may = self.reach.may(start)
            possible = [c for s in may.symbols | self.reach.around_requests(start) for c in by_caller[s]
                        if not self.goes_elsewhere(c)]
            if not sent or may.opaque or any(c.confidence != EXACT or c.route not in routes for c in possible):
                continue
            targets = {c.route for c, _ in sent}
            excluded = {c.route for c in possible}
            first = routes[sent[0][0].route]
            others = sorted(
                (r for r in routes.values() if r.id not in excluded and any(c.route == r.id for c in self.calls)),
                key=lambda r: (r.path != first.path, r.pattern),
            )
            component = self.symbols[start]
            names = " → ".join(f"`{self.symbols[e.dst].name}`" for e in sent[0][1])
            question = self.ask(
                "request", "architecture", 2, f"Which backend route can {self.label(start)} send a request to?",
                [f"`{routes[t].method} {routes[t].pattern}`" for t in targets],
                [f"`{r.method} {r.pattern}`" for r in others],
                (f"It calls {names}, which sends the request." if names else "It sends the request itself."),
                [self.of(component.id), *(self.step(e) for _, chain in sent for e in chain),
                 *(self.at(c.path, c.line) for c, _ in sent)],
                about=[start, *targets], multi=len(targets) > 1,
            )
            if question and len(targets) <= 3:
                yield question

    def goes_elsewhere(self, call: HttpCall) -> bool:
        """A request to another site, such as api.github.com, with a path this project doesn't have."""
        host, path = split_host(call.url)
        if call.route or host is None or LOCAL_HOST.match(host) or PARAM in host:
            return False
        return not any(matches(segments(path), segments(r.pattern)) is not None for r in self.routes)

    def changes(self) -> Iterator[Question]:
        """Which tables or models can this route change?"""
        models = list(dict.fromkeys(o.target for o in self.project.db_ops if o.target and not is_test(o.path) and o.api not in UNCLEAR_WRITES))
        for route in self.certain():
            if not route.handler:
                continue
            reached = self.reach.must(route.handler, RUNS)
            found = {}
            for symbol, chain in reached.items():
                for op in self.reach.operations[symbol]:
                    if op.action in WRITES and op.target and op.api not in UNCLEAR_WRITES:
                        found.setdefault(op.target, (op, chain))
            possible, unknown = self.reach.may_change([route.handler, *self.guards[route.id]], models)
            if not found or unknown or route.gaps:
                continue
            wrong = [m for m in models if m not in possible]
            question = self.ask(
                "data change", "data", 2,
                f"Which of these models does the code behind `{route.method} {route.pattern}` create, update or delete? "
                "(Ignore anything the database cascades by itself.)",
                [f"`{m}`" for m in found], [f"`{m}`" for m in wrong],
                " ".join(f"`{m}` is changed at {op.path}:{op.line}." for m, (op, _) in found.items()),
                [self.at(route.path, route.line), *(self.step(e) for _, chain in found.values() for e in chain),
                 *(self.at(op.path, op.line) for op, _ in found.values())],
                about=[route.id, route.handler], multi=True,
            )
            if question and len(found) <= 3:
                yield question

    def callers(self) -> Iterator[Question]:
        """If this function changes, what else has to be checked?"""
        incoming: dict[str, dict[str, Edge]] = defaultdict(dict)
        run_by_framework = {e.dst for e in self.project.edges if e.kind in ("depends", "event", "middleware", "handles")}
        for edge in self.project.edges:
            if edge.kind == "calls" and self.named(edge.src) and self.named(edge.dst) and self.own(edge.dst) and edge.dst not in run_by_framework:
                incoming[edge.dst].setdefault(edge.src, edge)
        candidates = [s for s in self.symbols if self.named(s) and self.own(s)]
        for target, callers in incoming.items():
            name = self.symbols[target].name
            program = self.reach.program[self.symbols[target].path]
            if not 2 <= len(callers) <= 3 or len(self.reach.named[(program, name)]) > 1:
                continue
            homes = {self.symbols[c].path for c in callers}
            folders = {h.rsplit("/", 1)[0] for h in homes}
            outside = [c for c in candidates if c not in callers and c != target and self.symbols[c].parent not in callers
                       and self.reach.program[self.symbols[c].path] == program
                       and not self._mentions(c, target)]
            outside.sort(key=lambda c: (self.symbols[c].path not in homes, self.symbols[c].path.rsplit("/", 1)[0] not in folders,
                                        self.symbols[c].path, self.symbols[c].line))
            # One option from each file first, so the file name alone doesn't give the answer away.
            spread = sorted(outside[:12], key=lambda c: hashlib.sha256(f"{target}{c}".encode()).hexdigest())
            question = self.ask(
                "callers", "change", 2 if len(callers) == 2 else 3,
                f"You add a required parameter to {self.label(target)}. Which of these functions call it directly, so their code has to change too?",
                [self.label(c) for c in callers], [self.label(c) for c in spread],
                f"Each of them calls `{name}` in its own body.",
                [self.of(target), *map(self.step, callers.values())], about=[target, *callers], multi=True, size=5,
            )
            if question:
                yield question

    def _mentions(self, symbol_id: str, target: str) -> bool:
        """Whether a function could call the target directly, by any name it knows it by."""
        if symbol_id not in self._known_names:
            path = self.symbols[symbol_id].path
            facts = self.space.files[path]
            words = set(re.findall(r"[\w$]+", self.reach.text(symbol_id)))
            for word in list(words):
                if (facts.module_id, word) in facts.locals:
                    words |= {w for _, w, _ in self.reach.declared(path, None, word)}
                for _, _, value in self.reach.bound.get((self.reach.program[path], word), ()):
                    words |= {w for _, w, _ in value}
                if word in facts.imports:  # may be imported under another name
                    found = self.space.resolver.lookup_module(path, word)
                    words.add(found.value if found else "")
            self._known_names[symbol_id] = words
        return bool({target, self.symbols[target].name} & self._known_names[symbol_id])

    def sequences(self) -> Iterator[Question]:
        """Put the journey of one request in order."""
        routes = {r.id: r for r in self.certain()}
        starts: dict[str, str] = {}
        for edge in self.project.edges:
            if edge.kind == "event" and self.named(edge.dst):
                starts.setdefault(edge.dst, edge.src)
        done = set()
        for start in starts:
            reached = self.reach.must(start, {"calls"})
            for call in self.calls:
                route = routes.get(call.route or "")
                if not route or call.confidence != EXACT or call.caller not in reached or route.id in done or route.gaps:
                    continue
                if not route.handler or route.framework not in ("express", "fastapi", "spring", "next"):
                    continue
                earlier = {s for g in self.guards[route.id] for s in self.reach.may(g).symbols}
                steps = [(f"{self.label(start)} runs in the browser", self.of(start))]
                for edge in reached[call.caller]:
                    steps.append((f"{self.label(edge.dst)} runs in the browser", self.step(edge)))
                steps.append((f"The browser sends `{route.method} {route.pattern}`", self.at(call.path, call.line)))
                if route.framework == "express":
                    steps += [(f"{self.label(g)} runs on the server", self.of(g)) for g in self.guards[route.id]]
                steps.append((f"{self.label(route.handler)} runs on the server", self.of(route.handler)))
                inside = self.reach.must(route.handler, {"calls", "implements"})
                last = next(((op, chain) for s, chain in inside.items() for op in self.reach.operations[s] if op.target
                             and not {s, *(e.dst for e in chain)} & earlier), None)
                if last:
                    steps += [(f"{self.label(e.dst)} runs on the server", self.step(e)) for e in last[1]]
                    verb = {"read": "reads", "write": "changes", "delete": "deletes from"}.get(last[0].action, "queries")
                    steps.append((f"{self.label(last[0].caller)} {verb} `{last[0].target}` in the database", self.at(last[0].path, last[0].line)))
                if not 4 <= len(steps) <= 8 or len({s for s, _ in steps}) != len(steps):
                    continue
                done.add(route.id)
                key = hashlib.sha256(f"order|{start}|{route.id}".encode()).hexdigest()[:12]
                options = [s for s, _ in steps]
                random.Random(key).shuffle(options)
                yield Question(
                    "sequence", "architecture", 3, "order",
                    "Put these steps of one request in the order they happen.", options, [options.index(s) for s, _ in steps],
                    "Each step triggers the next one.", [e for _, e in steps], "", [route.id, start, route.handler], key,
                )


def build_questions(space: Workspace) -> list[Question]:
    """Every question the project's code can prove, including the break-it drills."""
    from .drills import Drills
    from .parts import Parts

    builder = Builder(space)
    return [*builder.build(), *Drills(builder).build(), *Parts(builder).build()]
