"""Questions to answer in your own words, with the facts that a good answer holds.

The facts come from proven links only. "Can" means: the code does it, unless it stops earlier.
"""

from __future__ import annotations

import hashlib
import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass, field

from tree_sitter import Node

from .analyze import Workspace
from .discover import is_test
from .model import EXACT, DbOp, Edge, Route
from .questions import Builder, Evidence
from .redact import redact

INSIDE = {"calls", "creates", "implements"}
ON_PAGE = {"calls": "calls", "creates": "creates", "renders": "shows", "event": "runs", "implements": "calls"}
VERBS = {"read": "read", "write": "write to", "delete": "delete from", "query": "query"}
MAX_OPERATIONS = 4  # database facts for one question, so that an answer can cover them
MAX_CODE = 8_000  # characters of code for one explanation, so that it fits into one request
LONG = 60  # lines. Of a longer function, only the start and the lines around the facts are used

# What a package is for. The start of an import decides.
CHOICES = {
    "express": ("Express", "the server"), "fastapi": ("FastAPI", "the server"), "flask": ("Flask", "the server"),
    "django": ("Django", "the server"), "org.springframework.web": ("Spring", "the server"), "next": ("Next.js", "the website"),
    "mongoose": ("MongoDB with Mongoose", "the database"), "sqlalchemy": ("SQLAlchemy", "the database"),
    "@prisma/client": ("Prisma", "the database"), "sequelize": ("Sequelize", "the database"), "pymongo": ("MongoDB", "the database"),
    "psycopg2": ("PostgreSQL", "the database"), "pg": ("PostgreSQL", "the database"), "sqlite3": ("SQLite", "the database"),
    "org.springframework.data": ("Spring Data", "the database"), "@supabase/supabase-js": ("Supabase", "the database"),
    "@supabase/ssr": ("Supabase", "the database"), "mongodb": ("MongoDB", "the database"), "motor": ("MongoDB", "the database"),
    "asyncpg": ("PostgreSQL", "the database"), "psycopg": ("PostgreSQL", "the database"), "postgres": ("PostgreSQL", "the database"),
    "@vercel/postgres": ("PostgreSQL", "the database"), "better-sqlite3": ("SQLite", "the database"), "aiosqlite": ("SQLite", "the database"),
    "mysql": ("MySQL", "the database"), "mysql2": ("MySQL", "the database"), "pymysql": ("MySQL", "the database"), "drizzle-orm": ("Drizzle", "the database"),
    "typeorm": ("TypeORM", "the database"), "@nestjs/typeorm": ("TypeORM", "the database"), "org.apache.ibatis": ("MyBatis", "the database"),
    "redis": ("Redis", "data that must be there quickly"), "ioredis": ("Redis", "data that must be there quickly"), "@upstash/redis": ("Redis", "data that must be there quickly"),
    "jsonwebtoken": ("JSON Web Tokens", "logins"), "jwt": ("JSON Web Tokens", "logins"), "jose": ("JSON Web Tokens", "logins"),
    "io.jsonwebtoken": ("JSON Web Tokens", "logins"), "express-session": ("server sessions", "logins"), "flask_login": ("Flask-Login", "logins"),
    "bcrypt": ("bcrypt", "passwords"), "bcryptjs": ("bcrypt", "passwords"), "passlib": ("Passlib", "passwords"),
    "redux": ("Redux", "shared data in the browser"), "react-redux": ("Redux", "shared data in the browser"),
    "@reduxjs/toolkit": ("Redux", "shared data in the browser"), "zustand": ("Zustand", "shared data in the browser"),
    "react": ("React", "the user interface"), "react-router-dom": ("React Router", "the addresses of the pages"),
    "react-router": ("React Router", "the addresses of the pages"),
    "tailwindcss": ("Tailwind CSS", "the look"), "axios": ("Axios", "requests to servers"),
    "@tanstack/react-query": ("TanStack Query", "data from servers"), "react-query": ("TanStack Query", "data from servers"),
    "nodemailer": ("Nodemailer", "sending e-mail"), "stripe": ("Stripe", "payments"), "@stripe/stripe-js": ("Stripe", "payments"),
    "socket.io": ("Socket.IO", "live updates"), "socket.io-client": ("Socket.IO", "live updates"), "zod": ("Zod", "checking input"),
}


@dataclass
class Fact:
    text: str
    evidence: list[Evidence]
    kind: str = ""  # sends, guard, handler, helper, operation, protects, caller, used, point
    names: list[str] = field(default_factory=list)  # its functions, in the order of the text. For `protects` and `used`: the routes
    action: str = ""  # of an operation: read, write, delete, query
    target: str = ""  # of an operation: the model or table
    hint: str = ""  # of a point, which no code proves: the question that leads to it


@dataclass
class CodeLine:
    ref: str  # `A12`: a letter for the file and the number of the line
    path: str
    line: int
    text: str
    inside: str  # the function it belongs to, such as `OrderService.save`
    uses: str = ""  # the models it reads or changes, which are not always named on the line itself


@dataclass
class OpenQuestion:
    kind: str  # request, page, change, choice, technology, design, idea, pitch
    level: int
    prompt: str
    topic: str  # what an explanation has to describe
    facts: list[Fact]  # empty for a choice: only the author knows the answer
    code: list[CodeLine] = field(default_factory=list)
    names: list[str] = field(default_factory=list)  # classes and models of the project
    calls: list[list[str]] = field(default_factory=list)  # [caller, called] for the functions in `code`
    about: list[str] = field(default_factory=list)
    id: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> OpenQuestion:
        facts = [Fact(**{**f, "evidence": [Evidence(**e) for e in f["evidence"]]}) for f in data["facts"]]
        return cls(**{**data, "facts": facts, "code": [CodeLine(**c) for c in data["code"]]})


class OpenBuilder:
    def __init__(self, space: Workspace):
        self.base = Builder(space)
        self.space, self.reach, self.symbols = space, self.base.reach, self.base.symbols
        self.names = sorted({s.name for s in self.symbols.values() if s.name[:1].isupper() and s.kind != "module"}
                            | {o.target for o in space.project.db_ops if o.target})
        self.uses: dict[tuple[str, int], list[str]] = defaultdict(list)
        for op in space.project.db_ops:
            if op.target:
                self.uses[op.path, op.line].append(op.target)
        self._clean: dict[str, list[str]] = {}

    def build(self) -> list[OpenQuestion]:
        return [*self.requests(), *self.pages(), *self.changes(), *self.page_changes(), *self.choices()]

    # --- questions ------------------------------------------------------

    def requests(self) -> Iterator[OpenQuestion]:
        """What happens when this request arrives?"""
        methods: dict[tuple[str, str], set[str]] = defaultdict(set)
        for route in self.base.routes:
            methods[route.pattern, route.handler].add(route.method)
        for route in self.base.certain():
            # A form page is often one function for GET and POST. Only the POST can reach all of its code.
            if not route.handler or (route.method == "GET" and len(methods[route.pattern, route.handler]) > 1):
                continue
            where = [self.base.at(route.path, route.line), *(self.base.at(p, n) for p, n, _ in route.mounts)]
            facts = []
            senders = {c.caller: c for c in self.base.calls if c.route == route.id and c.confidence == EXACT and self.base.named(c.caller)}
            for sender, call in list(senders.items())[:1]:
                facts.append(Fact(f"{self.base.label(sender)} sends this request.", [self.base.at(call.path, call.line)], "sends", [self.name(sender)]))
            guards = self.base.before(route)
            same = Counter(map(self.name, guards))
            for guard, chain in guards.items():
                shown = self.base.label(guard) if same[self.name(guard)] > 1 else f"`{self.name(guard)}`"
                facts.append(Fact(f"{shown} runs before the handler.",
                                  [*where, *map(self.base.step, chain), self.base.of(guard)], "guard", [self.name(guard)]))
            if self.base.named(route.handler):
                facts.append(Fact(f"`{self.name(route.handler)}` handles the request.", [where[0], self.base.of(route.handler)],
                                  "handler", [self.name(route.handler)]))
            found = [(op, chain) for op, chain in self.operations(route.handler) if op.caller not in guards]
            facts += [self.operation(route.handler, op, chain) for op, chain in found]
            helpers = [] if found else self.helpers(route.handler, guards)
            facts += [Fact(f"{self.called([route.handler, e.dst])}.", [self.base.step(e), self.base.of(e.dst)],
                           "helper", [self.name(route.handler), self.name(e.dst)]) for e in helpers]
            if len(facts) >= (2 if found else 3) and (found or helpers):
                functions = [route.handler, *(e.dst for _, chain in found for e in chain), *(e.dst for e in helpers), *guards]
                what = f"hat happens when someone sends `{route.method} {route.pattern}`"
                yield self.question("request", 1, f"W{what}? Follow the request through your code.", f"w{what}",
                                    facts, functions, [route.id, route.handler])

    def pages(self) -> Iterator[OpenQuestion]:
        """What happens when somebody opens this page?"""
        screens = self.base.screens
        for screen in screens.known:
            shown = self.name(screen.component)
            facts = [Fact(f"`{shown}` shows this page.", [self.base.at(screen.path, screen.line), self.base.of(screen.component)], "handler", [shown],
                          hint="Which component shows this page?")]
            data = sorted(screens.data(screen), key=lambda f: f[0].action not in ("write", "delete"))[:MAX_OPERATIONS]
            facts += [self.operation(screen.component, op, chain) for op, chain in data]
            sent = {}
            for call, chain in screens.sends(screen):
                if call.confidence == EXACT:
                    sent.setdefault(call.route, (call, chain))
            for route, (call, chain) in list(sent.items())[: max(1, MAX_OPERATIONS - len(data))]:
                facts.append(Fact(f"{self.base.label(call.caller)} can send `{route.removeprefix('route::')}`.",
                                  [*map(self.base.step, chain), self.base.at(call.path, call.line)], "sends", [self.name(call.caller)],
                                  hint="Which request does this page send, and from which function?"))
            if len(facts) == 1:  # it only puts components together
                facts += [Fact(f"`{shown}` shows `{self.name(e.dst)}`.", [self.base.step(e), self.base.of(e.dst)], "helper", [shown, self.name(e.dst)],
                               hint="Which of your components are on this page?") for e in screens.shows(screen)[:3]]
            if len(facts) >= 2:
                functions = [screen.component, *(op.caller for op, _ in data), *(call.caller for call, _ in sent.values())]
                yield self.question("page", 1, f"Explain the page `{screen.address}` from your code. Which component shows it, and where does its data come from or go to?",
                                    f"what the page `{screen.address}` shows, and where its data comes from or goes to", facts, functions, [screen.id, screen.component])

    def page_changes(self) -> Iterator[OpenQuestion]:
        """What depends on this function, if pages use it without a request?"""
        screens, used = self.base.screens, defaultdict(list)
        handlers = {r.handler for r in self.base.routes}
        for screen in screens.known:
            for symbol, chain in screens.does(screen).items():
                if chain and symbol not in handlers and self.base.named(symbol) and self.base.reach.operations[symbol]:
                    used[symbol].append((screen, chain))
        for symbol, uses in used.items():
            work = self.operations(symbol)
            callers = {e.src: e for e in self.space.project.edges if e.dst == symbol and e.kind in ("calls", "event") and e.confidence == EXACT and self.base.named(e.src)}
            if not work or not callers:
                continue
            facts = [Fact(f"`{self.name(caller)}` calls it.", [self.base.step(edge)], "caller", [self.name(caller)]) for caller, edge in list(callers.items())[:3]]
            shown = [f"`{s.address}`" for s, _ in uses[:5]]
            more = f" and {len(uses) - 5} more" if len(uses) > 5 else ""
            facts.append(Fact(f"The page{'s' if len(uses) > 1 else ''} {', '.join(shown)}{more} use{'' if len(uses) > 1 else 's'} it.",
                              [self.base.step(e) for e in uses[0][1]], "used", [f"page {s.address if s.address != '/' else '/home'}" for s, _ in uses[:5]],
                              hint="Which pages need it?"))
            facts += [self.operation(symbol, op, chain) for op, chain in work]
            yield self.question("change", 2, f"Suppose {self.base.label(symbol)} did nothing any more. What would stop working, and why?",
                                f"what {self.base.label(symbol)} does, and what its callers do with it", facts, [symbol, *callers], [symbol, *callers])

    def changes(self) -> Iterator[OpenQuestion]:
        """What depends on this function?"""
        guarded: dict[str, list[Route]] = defaultdict(list)
        used: dict[str, list[tuple[Route, list[Edge]]]] = defaultdict(list)
        handlers = {r.handler for r in self.base.routes}
        for route in self.base.certain():
            for guard in self.base.before(route):
                guarded[guard].append(route)
            if route.handler:
                for symbol, chain in self.reach.must(route.handler, INSIDE).items():
                    if chain:
                        used[symbol].append((route, chain))
        for guard, routes in guarded.items():
            if not self.base.named(guard):
                continue
            facts = [Fact(f"It runs before the handler of {self.listed(routes)}.", [self.base.at(r.path, r.line) for r in routes[:5]],
                          "protects", [f"{r.method} {r.pattern}" for r in routes[:5]])]
            facts += [self.operation(guard, op, chain) for op, chain in self.operations(guard)]
            if len(facts) >= 2:
                yield self.question("change", 2, f"Suppose {self.base.label(guard)} no longer ran. Which requests would that affect, "
                                    "and what would be missing?", f"what {self.base.label(guard)} does", facts, [guard], [guard])
        for symbol, uses in used.items():
            if not self.base.named(symbol) or symbol in handlers or symbol in guarded:
                continue
            callers = {e.src: e for e in self.space.project.edges
                       if e.dst == symbol and e.kind == "calls" and e.confidence == EXACT and self.base.named(e.src)}
            work = self.operations(symbol)
            if not callers or not work:
                continue
            facts = [Fact(f"`{self.name(caller)}` calls it.", [self.base.step(edge)], "caller", [self.name(caller)])
                     for caller, edge in list(callers.items())[:3]]
            routes = [route for route, _ in uses]
            facts.append(Fact(f"The code behind {self.listed(routes)} uses it.",
                              [self.base.at(routes[0].path, routes[0].line), *map(self.base.step, uses[0][1])],
                              "used", [f"{r.method} {r.pattern}" for r in routes[:5]]))
            facts += [self.operation(symbol, op, chain) for op, chain in work]
            yield self.question("change", 2, f"Suppose {self.base.label(symbol)} did nothing any more. What would stop working, and why?",
                                f"what {self.base.label(symbol)} does, and what its callers do with it", facts, [symbol, *callers],
                                [symbol, *callers])

    def technologies(self) -> dict[str, dict[str, list[Evidence]]]:
        """What the project uses, by purpose, with the lines that import it."""
        found: dict[str, dict[str, list[Evidence]]] = defaultdict(lambda: defaultdict(list))
        for path, facts in self.space.files.items():
            for used in facts.imports.values() if not is_test(path) else ():
                key = next((k for k in CHOICES if used.module == k or used.module.startswith((k + ".", k + "/"))), None)
                if key:
                    name, purpose = CHOICES[key]
                    found[purpose][name].append(self.base.at(path, used.line))
        return found

    def choices(self) -> Iterator[OpenQuestion]:
        """Why this technology? The code shows that it is used, but not why."""
        for purpose, names in self.technologies().items():
            name, places = max(names.items(), key=lambda item: len(item[1]))
            question = self.question("choice", 3, f"Your project uses {name} for {purpose}. Why did you choose it, what else could you "
                                     "have used, and what is a drawback of your choice?", "", [], [], [f"{purpose}: {name}"])
            question.code = self.lines([(places[0].path, places[0].line)], [])
            yield question

    # --- helpers --------------------------------------------------------

    def name(self, symbol_id: str) -> str:
        return self.symbols[symbol_id].name

    def listed(self, routes: list[Route]) -> str:
        shown = [f"`{r.method} {r.pattern}`" for r in routes]
        return ", ".join(shown[:5]) + (f" and {len(shown) - 5} more" if len(shown) > 5 else "")

    def operations(self, start: str) -> list[tuple[DbOp, list[Edge]]]:
        """What a function does in the database, itself or through others. Changes come before reads."""
        found = {}
        for symbol, chain in self.reach.must(start, INSIDE).items():
            for op in self.reach.operations[symbol]:
                if op.target and (symbol == start or self.base.named(symbol)):
                    found.setdefault((symbol, op.action, op.target), (op, chain))
        return sorted(found.values(), key=lambda f: f[0].action not in ("write", "delete"))[:MAX_OPERATIONS]

    def helpers(self, start: str, known: Iterable[str]) -> list[Edge]:
        """The first functions of the project that this one calls."""
        found = {e.dst: e for e in sorted(self.reach.out[start], key=lambda e: -e.line)
                 if e.kind == "calls" and e.confidence == EXACT and self.base.named(e.dst) and e.dst not in known and not self.simple(e.dst)}
        return sorted(found.values(), key=lambda e: e.line)[:3]

    def simple(self, symbol_id: str) -> bool:
        """A function such as `getId() { return id; }`. Nobody has to mention it in an interview."""
        symbol = self.symbols[symbol_id]
        return symbol.end_line - symbol.line <= 2 and not any(c.caller == symbol_id for c in self.space.files[symbol.path].calls)

    def operation(self, start: str, op: DbOp, chain: list[Edge]) -> Fact:
        does = f"can {VERBS.get(op.action, 'use')} `{op.target}` in the database"
        if op.api == "MyBatis":  # the target is the class that holds the queries, not a table
            does = f"can {VERBS.get(op.action, 'use')} the database through `{op.target}`"
        path = [start, *(e.dst for e in chain[:1]), *([op.caller] if len(chain) > 1 else [])]
        first = ON_PAGE.get(chain[0].kind, "calls") if chain else ""
        return Fact(f"{self.called(path, first)}{', which' if chain else ''} {does}.", [*map(self.base.step, chain), self.base.at(op.path, op.line)],
                    "operation", [self.name(s) for s in path], op.action, op.target)

    def called(self, symbols: list[str], verb: str = "calls") -> str:
        """`a` calls `b`, which leads to `c`. Functions with the same name are told apart by their file."""
        names = [self.name(s) for s in symbols]
        shown = ["The handler" if not self.base.named(s) else self.base.label(s) if names.count(n) > 1 else f"`{n}`"
                 for s, n in zip(symbols, names, strict=True)]
        return shown[0] + "".join(f"{link}{name}" for link, name in zip((f" {verb} ", ", which leads to "), shown[1:], strict=False))

    def question(self, kind: str, level: int, prompt: str, topic: str, facts: list[Fact], functions: list[str],
                 about: list[str]) -> OpenQuestion:
        for fact in facts:
            fact.evidence = list({(e.path, e.line): e for e in fact.evidence}.values())
        places = [(e.path, e.line) for f in facts for e in f.evidence]
        key = hashlib.sha256(f"{kind}|{prompt}".encode()).hexdigest()[:12]
        code = self.lines(places, functions)
        shown = {(line.path, line.inside) for line in code if line.inside}
        calls = {(self.name(e.src), self.name(e.dst)) for e in self.space.project.edges
                 if e.kind in INSIDE and {self.place(e.src), self.place(e.dst)} <= shown}
        return OpenQuestion(kind, level, prompt, topic, facts, code, self.names, sorted(map(list, calls)), about, key)

    def place(self, symbol_id: str) -> tuple[str, str]:
        """The file and the full name of a function: `("a/Orders.java", "Orders.save")`."""
        path, name = symbol_id.split("::", 1)
        return path, re.sub(r"#\d+", "", name)

    # --- the code for an explanation ------------------------------------

    def lines(self, places: list[tuple[str, int]], functions: list[str]) -> list[CodeLine]:
        """The lines that prove the facts, then the functions around them, as long as there is room."""
        chosen: dict[tuple[str, int], str] = {}
        room = MAX_CODE
        blocks = [[place] for place in dict.fromkeys(places)]
        for symbol in map(self.symbols.get, dict.fromkeys(functions)):
            whole = range(symbol.line, symbol.end_line + 1)
            if len(whole) > LONG:
                near = {n for p, line in places if p == symbol.path for n in range(line - 5, line + 6)}
                whole = [n for n in whole if n < symbol.line + 15 or n in near]
            blocks.append([(symbol.path, n) for n in whole])
        for block in blocks:
            new = {p: self.clean(*p) for p in block if p not in chosen and self.clean(*p).strip()}
            size = sum(len(text) + 8 for text in new.values())
            if size <= room:
                chosen |= new
                room -= size
        files = list(dict.fromkeys(path for path, _ in chosen))[:26]
        return [CodeLine(f"{chr(65 + files.index(path))}{line}", path, line, chosen[path, line], self.inside(path, line),
                         " ".join(self.uses[path, line]))
                for path, line in sorted(chosen, key=lambda p: (files.index(p[0]) if p[0] in files else 99, p[1])) if path in files]

    def clean(self, path: str, line: int) -> str:
        """A line without secrets and comments. Comments can be outdated, or hold orders to an AI."""
        if path not in self._clean:
            code = without_comments(self.base.tree(path), self.space.lines(path))
            self._clean[path] = redact("\n".join(code))[0].split("\n")
        lines = self._clean[path]
        return lines[line - 1][:300] if 0 < line <= len(lines) else ""

    def inside(self, path: str, line: int) -> str:
        around = [s for s in self.symbols.values() if s.path == path and s.kind != "module" and s.line <= line <= s.end_line]
        return self.place(min(around, key=lambda s: s.end_line - s.line).id)[1] if around else ""


def without_comments(root: Node, lines: list[str]) -> list[str]:
    """The same lines, without comments and without the texts that describe Python functions."""
    left = [line.encode() for line in lines]
    waiting = [root]
    while waiting:
        node = waiting.pop()
        described = node.type == "expression_statement" and [c.type for c in node.children] == ["string"]
        if "comment" not in node.type and not described:
            waiting += node.children
            continue
        (first, start), (last, end) = node.start_point, node.end_point
        for number in range(first, min(last + 1, len(left))):
            line = left[number]
            begin, stop = start if number == first else 0, end if number == last else len(line)
            left[number] = line[:begin] + b" " * (stop - begin) + line[stop:]  # as long as before, for the next comment on it
    return [line.decode("utf-8", "replace").rstrip() for line in left]


def build_open_questions(space: Workspace) -> list[OpenQuestion]:
    return list({q.id: q for q in OpenBuilder(space).build()}.values())
