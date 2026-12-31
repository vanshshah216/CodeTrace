"""Explain the whole project: what it is, how its parts work together, and what each file is for.

No AI writes here. Every sentence is put together from the map, or quoted from the project's own README.
"""

from __future__ import annotations

import html
import json
import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import asdict
from functools import cached_property

from .discover import is_test
from .open_questions import Fact, OpenQuestion
from .parts import Parts
from .questions import Evidence, Question
from .reach import MIGHT_CHANGE
from .redact import redact
from .screens import Screen
from .study import OTHERS, Study

MOST_FILES = 15  # named for each part. The rest is counted
MOST_SCREENS = 60
MOST_SETTINGS = 40
MOST_COMMANDS = 10
LONGEST = 400  # characters of the project's own words

PARTS = {
    "Pages": "What a visitor can open.",
    "Server": "What answers requests, and what runs before that.",
    "Data": "What is stored, and how the code gets to it.",
    "Components": "Pieces of the screen that the pages put together.",
    "Logic and helpers": "Functions that the other parts call.",
    "Scripts": "Programs that somebody starts by hand.",
    "Settings of the tools": "How the tools behave that build and run the project.",
    "Tests": "What checks the rest.",
    "Ready-made parts": "Copied from shadcn/ui. CodeTrace asks nothing about them, but say openly that you didn't write them.",
}
TOOLS = re.compile(r"(?:^|/)(?:[\w-]+\.config\.[cm]?[jt]s|\.?eslintrc\.c?js|\.prettierrc\.c?js|setup\.py|next-env\.ts|[\w-]*setupTests\.[jt]sx?|reportWebVitals\.[jt]s)$")
SCRIPT = re.compile(r"(?:^|/)(?:scripts?|bin|tools|seeds?|seeders?)/|(?:^|/)[\w-]*(?:seeder|seed)\.[cm]?[jt]s$|(?:^|/)manage\.py$")
STORED = re.compile(r"(?:^|/)(?:models?|schemas?|entit(?:y|ies)|domain|repositor(?:y|ies)|db|database|migrations)(?:/|\.\w+$)|(?:Repository|Entity)\.java$", re.IGNORECASE)
COMPONENT = re.compile(r"(?:^|/)components?/|\.[jt]sx$")
MODEL = re.compile(r"\bmodel(?:<[^>(]*>)?\(\s*[\"'](\w+)[\"']")  # Mongoose
TOOL = {"next": "Next.js", "tailwind": "Tailwind CSS", "postcss": "PostCSS", "vite": "Vite", "vitest": "Vitest", "eslint": "ESLint", "prettier": "Prettier", "jest": "Jest",
        "playwright": "Playwright", "webpack": "Webpack", "babel": "Babel", "craco": "Create React App", "drizzle": "Drizzle", "cypress": "Cypress"}
FRAMES = {"layout": "The frame around every page in its folder.", "loading": "Shown while a page in its folder is loading.",
          "error": "Shown when a page in its folder fails.", "not-found": "Shown when an address leads nowhere."}
BEFORE_ALL = re.compile(r"^(?:.*/)?(?:src/)?(?:middleware|proxy)\.[jt]s$")  # Next.js runs this file before pages and requests
OLD = re.compile(r"(?:^|/)(?:migrations|alembic)/")  # how the tables came to be, step by step
TABLES = {"MongoDB": "collection", "MongoDB with Mongoose": "collection", "Supabase": "table", "PostgreSQL": "table", "MySQL": "table", "SQLite": "table"}

# What a tool wrote into the README or the page, and not the author.
BEGINNING = 20_000  # characters of a README. What the project is stands at the top
TEMPLATE = re.compile(
    r"bootstrapped with|create[- ](?:next|react)[- ]app|provides a minimal setup|automatically synced|generated (?:by|with)|built with v0|v0\.(?:app|dev)|vite \+ react"
    r"|web site created using|lovable|this template|getting started|perform common tasks", re.IGNORECASE)
POINTER = re.compile(r"(?:see|for more|you can find|note\b|warning|first|to (?:run|start|install|get|use|update))\b", re.IGNORECASE)  # no description
USAGE = re.compile(r"\b(?:install\w*|quick ?start|set ?up|getting started|usage|run\w*|requirements?|prerequisites?|licen[cs]e|deploy\w*)\b", re.IGNORECASE)
TITLE = re.compile(r"\btitle:\s*(?:\{\s*(?:default|absolute):\s*)?([\"'`])((?:(?!\1)[^\\\n]|\\.){1,300})\1")
DESCRIPTION = re.compile(r"\bdescription:\s*([\"'`])((?:(?!\1)[^\\]|\\.){1,900})\1")
PAGE_TITLE = re.compile(r"<title>([^<]{2,200})</title>", re.IGNORECASE)
PAGE_TEXT = re.compile(r"<meta\s+name=[\"']description[\"']\s+content=([\"'])((?:(?!\1).){2,600})\1", re.IGNORECASE | re.DOTALL)


class Guide:
    def __init__(self, study: Study, quiz: Iterable[Question], questions: Iterable[OpenQuestion]):
        self.study, self.b, self.space = study, study.base, study.space
        self.project, self.screens = study.space.project, study.base.screens
        self.symbols = study.base.symbols
        self.questions = list(questions)
        self.skills = {q.skill for q in quiz}
        self.parts = Parts(self.b)
        self.settings = self.parts.settings()
        self.packages = self.parts.packages()
        self.websites = study.open.technologies().get("the website", {})
        self.stores = study.open.technologies().get("the database", {})  # name -> the lines that import it
        self.databases = [name for name in self.stores if name != "MongoDB" or "MongoDB with Mongoose" not in self.stores]
        self.ops = [op for op in self.project.db_ops if not is_test(op.path) and not OLD.search(op.path)]
        self.routes = self.b.routes
        self.guards = {r.id: self.b.guards[r.id] for r in self.routes}

    def build(self) -> dict:
        return {
            "about": self.about(),
            "story": [s for s in (self.pages(), self.server(), self.data(), self.protection(), self.outside()) if s["text"]],
            "example": self.example(),
            "screens": [self.screen(s) for s in self.screens.known[:MOST_SCREENS]],
            "commands": self.commands(),
            "settings": [{"name": name, "places": [asdict(e) for e in places.values()][:5]} for name, places in list(self.settings.items())[:MOST_SETTINGS]],
            "parts": self.files(),
            "first": self.first(),
        }

    # --- in the words of the author -------------------------------------

    def about(self) -> dict | None:
        """What the project says about itself. None if nobody wrote anything about it."""
        for text, path, line in self.own_words():
            text = " ".join(redact(html.unescape(text))[0].split())
            if len(text) >= 12 and not TEMPLATE.search(text):
                return {"text": text if len(text) <= LONGEST else text[:LONGEST].rsplit(" ", 1)[0] + " …", "path": path, "line": line}
        return None

    def own_words(self) -> Iterator[tuple[str, str, int]]:
        notes = sorted(self.space.notes, key=lambda p: (p.count("/"), p))
        readme = [p for p in notes if not p.lower().endswith(".html")]
        for path in (p for p in readme if p.count("/") == readme[0].count("/")):  # those of folders are about a part
            yield from ((text, path, line) for text, line in _paragraphs(self.space.notes[path]))
        for path in sorted((p for p in self.space.files if re.search(r"(?:^|/)app/(?:.*/)?layout\.[jt]sx?$", p)), key=lambda p: p.count("/")):
            code = "\n".join(self.space.lines(path))
            if "metadata" in code:
                yield from _titled(code, path, TITLE.search(code), DESCRIPTION.search(code), 2)
        for path in (p for p in notes if p.lower().endswith(".html")):
            code = self.space.notes[path]
            yield from _titled(code, path, PAGE_TITLE.search(code), PAGE_TEXT.search(code), None)
        for path, text in sorted(self.space.configs.items(), key=lambda c: c[0].count("/")):
            if path.endswith("package.json"):
                yield str(_json(text).get("description") or ""), path, 1

    # --- how it works ---------------------------------------------------

    def pages(self) -> dict:
        screens, text, proof = self.screens.all, [], []
        if screens:
            by_file = [s for s in screens if self.of_next(s)]
            how = ("Next.js makes each of them from a file, so the folders decide the addresses." if len(by_file) == len(screens)
                   else "" if by_file else f"`{self.b.short(screens[0].path)}` decides which component belongs to which address.")
            text.append(f"Visitors can open {_count(len(screens), 'page')}. {how}".strip())
            proof.append(self.b.at(screens[0].path, screens[0].line))
        start = next((s for s in self.screens.known if s.address == "/"), None)
        shown = [f"`{self.symbols[e.dst].name}`" for e in self.screens.shows(start)] if start else []
        if start:
            text.append(f"The start page is `{self.symbols[start.component].name}`" + (f". It puts together {_list(shown, 6)}." if len(shown) > 1 else "."))
            proof.append(self.b.of(start.component))
        busy = max(self.screens.known, key=lambda s: len(self.needs(s)), default=None)
        if busy and len(self.needs(busy)) > 1:
            text.append(f"The page `{busy.address}` is connected with {_list([f'`{n}`' for n in self.needs(busy)], 6)}.")
            proof.append(self.b.of(busy.component))
        return self.section("pages", "What a visitor sees", text, proof, "architecture")

    def server(self) -> dict:
        text, proof = [], []
        if self.routes:
            text.append(f"The server answers {_count(len(self.routes), 'request')}" + (f", such as `{self.name(self.routes[0])}`." if len(self.routes) > 1 else f": `{self.name(self.routes[0])}`."))
            areas = Counter(filter(None, (_area(r.pattern) for r in self.routes)))
            if len(areas) > 1 and len(self.routes) > 3:
                text.append(f"Grouped by address: {_list([f'`{a}` ({n})' for a, n in areas.most_common()], 6)}.")
            files = Counter(r.path for r in self.routes)
            if len(files) > 1 and max(files.values()) > 2:
                text.append(f"They are declared in {_list([f'`{self.b.short(p)}` ({n})' for p, n in files.most_common()], 4)}.")
            proof += [self.b.at(r.path, r.line) for r in self.routes[:1]]
            called = {c.route for c in self.b.calls if c.route}
            alone = [r for r in self.routes if r.id not in called and "*" not in r.pattern and "..." not in r.pattern]
            if called and alone and all(c.route or self.b.goes_elsewhere(c) for c in self.b.calls):
                text.append(f"For {_list([f'`{self.name(r)}`' for r in alone], 4)}, nothing in this project was found that sends {'it' if len(alone) == 1 else 'them'}.")
        return self.section("server", "What the server does", text, proof, "api")

    def data(self) -> dict:
        text, proof = [], []
        users: dict[str, dict[str, None]] = defaultdict(dict)
        done: dict[str, set[str]] = defaultdict(set)
        first = {}
        for op in self.ops:
            if op.target and op.api != "MyBatis":  # there, the target is a class with queries
                users[op.target][op.caller] = None
                done[op.target].add(op.action)
                first.setdefault(op.target, op)
        if users:
            names = sorted(users, key=lambda t: (-len(users[t]), t))
            thing = next((TABLES[d] for d in self.databases if d in TABLES), "model")
            stores = [d for d in self.databases if d in TABLES]
            if self.databases:
                text.append(f"The data is kept in {_list(stores, 3)}." if stores else f"The code works with the database through {_list(self.databases, 3)}.")
            text.append(f"It uses {_count(len(names), thing)}: {_list([f'`{n}`' for n in names], 8)}.")
            proof.append(self.b.at(first[names[0]].path, first[names[0]].line))
            direct = [s for s in self.screens.known if self.screens.data(s)]
            if direct:
                text.append(f"{_count(len(direct), 'page')} {'gets' if len(direct) == 1 else 'get'} data from the database without a request to your own server, such as `{direct[0].address}`.")
                proof.append(self.b.at(self.screens.data(direct[0])[0][0].path, self.screens.data(direct[0])[0][0].line))
            unclear = any(not o.target or o.action == "query" for o in self.ops)
            maybe = " ".join(u.text.lower() for u in self.project.unresolved if MIGHT_CHANGE.match(u.text.rsplit(".", 1)[-1]))
            only = [n for n in names if done[n] == {"read"} and n.lower() not in maybe] if not unclear else []
            if only:
                text.append(f"For {_list([f'`{n}`' for n in only], 5)}, only reading was found. Be ready to say how the data gets in there.")
        return self.section("data", "Where the data lives", text, proof, "data")

    def protection(self) -> dict:
        text, proof = [], []
        guards = Counter(g for found in self.guards.values() for g in found if self.b.named(g))
        checked = sum(1 for found in self.guards.values() if found)
        if guards:
            same = Counter(self.symbols[g].name for g in guards)
            names = [f"{self.b.label(g) if same[self.symbols[g].name] > 1 else f'`{self.symbols[g].name}`'} ({n})" for g, n in guards.most_common()]
            how_many = f"all {checked}" if checked == len(self.routes) else f"{checked} of {len(self.routes)}"
            text.append(f"For {how_many} requests, functions were found that run first: {_list(names, 5)}.")
            proof += [self.b.of(g) for g, _ in guards.most_common(2)]
        elif self.routes and self.unchecked:
            text.append(f"No function was found that runs before {'the request' if len(self.routes) == 1 else 'the requests'}, so each handler has to check by itself who is asking.")
        for path in self.before_all:
            text.append(f"Next.js runs `{self.b.short(path)}` before pages and requests.")
            proof.append(self.b.at(path, 1))
        direct = next((op for s in self.screens.known if self.study.in_browser(s) for op, _ in self.screens.data(s) if op.api == "Supabase"), None)
        if direct:
            proof.append(self.b.at(direct.path, direct.line))
            text.append("Where a browser asks Supabase directly, only the rules inside the database decide who may read what. Know these rules: they are not in this code.")
        return self.section("protection", "Who may do what", text, proof, "security" if guards else "")

    @property
    def unchecked(self) -> bool:
        """Nothing runs before the requests, and nothing is left that could and wasn't understood."""
        plain = all(r.framework in ("express", "nextjs") and r.handler and not r.gaps for r in self.routes)
        return plain and not self.before_all

    @cached_property
    def before_all(self) -> list[str]:
        """The file that Next.js runs first. It has to stand next to the folder with the pages."""
        found = [p for p in self.space.files if BEFORE_ALL.match(p)]
        return [p for p in found if any(o.startswith((f"{p.rpartition('/')[0]}/app/".lstrip("/"), f"{p.rpartition('/')[0]}/pages/".lstrip("/"))) for o in self.space.files)]

    def outside(self) -> dict:
        text, proof = [], []
        for package, service in OTHERS.items():
            for path, line in list(self.packages.get(package, {}).items())[:1]:
                text.append(f"`{package}` connects the project with {service}, in `{self.b.short(path)}`.")
                proof.append(line)
        if self.settings:
            names = sorted(self.settings, key=lambda n: (-len(self.settings[n]), n))
            text.append(f"It reads {_count(len(names), 'setting')} from outside the code: {_list([f'`{n}`' for n in names], 5)}.")
            proof.append(next(iter(self.settings[names[0]].values())))
        return self.section("outside", "What it needs from outside", text, proof, "")

    def section(self, name: str, title: str, text: list[str], proof: list[Evidence], skill: str) -> dict:
        """`skill` is what to practise about it, if there is a question."""
        places = {(e.path, e.line): asdict(e) for e in proof}
        return {"id": name, "title": title, "text": text, "evidence": list(places.values())[:4], "skill": skill if skill in self.skills else ""}

    def example(self) -> dict | None:
        """One way through the whole project: the question that leads through the most parts, with its facts as steps."""
        def reach(question: OpenQuestion) -> tuple:
            kinds = Counter(f.kind for f in question.facts)
            return len(kinds), min(len(question.facts), 6), question.kind == "request", question.prompt
        found = max((q for q in self.questions if q.kind in ("request", "page") and len(q.facts) > 1), key=reach, default=None)
        if not found:
            return None
        about = found.about[0]
        route = next((r for r in self.b.routes if r.id == about and r.handler), None)
        others = list(self.services(route.handler)) if route else []
        return {"kind": found.kind, "name": about.removeprefix("route::").removeprefix("page: "), "about": about,
                "steps": [{"text": f.text, "evidence": [asdict(e) for e in f.evidence[-2:]]} for f in [*found.facts[: 8 - len(others[:2])], *others[:2]]]}

    def services(self, handler: str) -> Iterator[Fact]:
        """Services on the internet that this function certainly works with, itself or through others."""
        for function in dict.fromkeys([handler, *sorted(self.b.reach.must(handler))]):
            facts = self.space.files.get(self.symbols[function].path) if function in self.symbols else None
            for package, service in OTHERS.items() if facts else ():
                names = {alias for alias, used in facts.imports.items() if used.module.split("/")[0] == package or used.module == package}
                call = next((c for c in facts.calls if c.caller == function and (c.receiver[:1] or (c.name,))[0] in names), None)
                if call:
                    yield Fact(f"`{self.symbols[function].name}` uses `{package}`, which connects it with {service}.", [self.b.at(self.symbols[function].path, call.line)])

    # --- lists ----------------------------------------------------------

    def needs(self, screen: Screen) -> list[str]:
        """The tables a page uses and the requests it can send."""
        data = [op.target for op, _ in self.screens.data(screen)]
        return list(dict.fromkeys([*data, *(c.route.removeprefix("route::") for c, _ in self.screens.sends(screen))]))

    def screen(self, screen: Screen) -> dict:
        data = [op for op, _ in self.screens.data(screen)]
        return {
            "address": screen.address, "also": screen.also[:5], "component": screen.component, "path": screen.path, "line": screen.line,
            "shows": list(dict.fromkeys(e.dst for e in self.screens.shows(screen)))[:12],
            "reads": list(dict.fromkeys(o.target for o in data if o.action in ("read", "query"))),
            "changes": list(dict.fromkeys(o.target for o in data if o.action in ("write", "delete"))),
            "sends": list(dict.fromkeys(c.route for c, _ in self.screens.sends(screen)))[:20],
        }

    def commands(self) -> list[dict]:
        found = []
        for path, text in sorted(self.space.configs.items(), key=lambda c: (c[0].count("/"), c[0])):
            scripts = _json(text).get("scripts") if path.endswith("package.json") else None
            names = [n for n in scripts if isinstance(scripts[n], str) and re.fullmatch(r"[\w:.-]{1,40}", n)] if isinstance(scripts, dict) else []
            names.sort(key=lambda n: next((i for i, w in enumerate(("dev", "start", "server", "build", "test")) if n == w), 9))
            found += [{"run": f"npm run {n}", "folder": path.rpartition("/")[0], "does": redact(scripts[n])[0][:200]} for n in names]
        return found[:MOST_COMMANDS]

    def files(self) -> list[dict]:
        """Every file belongs to one part, and the most important ones get a sentence."""
        used = self.used
        groups: dict[str, list[str]] = {name: [] for name in PARTS}
        for path in self.space.files:
            groups[self.part(path)].append(path)
        found = []
        for name, paths in groups.items():
            if paths:
                shows = {self.symbols[s.component].path for s in self.screens.all if s.component}
                paths.sort(key=lambda p: (-len(used[p]), p) if name in ("Components", "Logic and helpers") else (p not in shows and name == "Pages", p.count("/"), p))
                shown = [] if name in ("Tests", "Ready-made parts") else paths[:MOST_FILES]
                found.append({"name": name, "about": PARTS[name], "total": len(paths), "files": [{"path": p, "text": self.sentence(p)} for p in shown]})
        return found

    def part(self, path: str) -> str:
        if is_test(path):
            return "Tests"
        if path in self.b.ready_made:
            return "Ready-made parts"
        if TOOLS.search(path):
            return "Settings of the tools"
        if SCRIPT.search(path):
            return "Scripts"
        if any(path in (s.path, self.symbols[s.component].path if s.component else "") for s in self.screens.all) or re.search(r"(?:^|/)app/(?:.*/)?(?:layout|loading|error|not-found)\.[jt]sx?$", path):
            return "Pages"
        if path in self.serving:
            return "Server"
        if STORED.search(path) or any(op.path == path for op in self.ops):
            return "Data"
        return "Components" if COMPONENT.search(path) else "Logic and helpers"

    @cached_property
    def serving(self) -> set[str]:
        functions = [*(r.handler for r in self.b.routes if r.handler), *(g for found in self.guards.values() for g in found)]
        return {r.path for r in self.b.routes} | {m[0] for r in self.b.routes for m in r.mounts} | {self.symbols[f].path for f in functions if f in self.symbols}

    @cached_property
    def used(self) -> dict[str, set[str]]:
        """The files that need this file. Tests don't count."""
        found: dict[str, set[str]] = defaultdict(set)
        for edge in self.project.edges:
            if edge.dst in self.symbols and self.symbols[edge.dst].path != edge.path and not is_test(edge.path):
                found[self.symbols[edge.dst].path].add(edge.path)
        for path, facts in self.space.files.items():
            find = {"python": self.space.resolver.find_python, "java": None}.get(facts.language, self.space.resolver.find_js)
            for used in facts.imports.values() if find and not is_test(path) else ():
                target = find(path, used.module)
                if target and target != path:
                    found[target].add(path)
        return found

    def sentence(self, path: str) -> str:
        """What this file is for, as far as the map proves it."""
        name = path.rsplit("/", 1)[-1].lstrip(".")
        tool = next((TOOL[t] for t in TOOL if name.startswith((f"{t}.config.", f"{t}rc."))), None)
        if tool:
            return f"The settings of {tool}."
        if re.search(r"(?:^|/)app/(?:.*/)?(?:layout|loading|error|not-found)\.[jt]sx?$", path):
            return FRAMES[name.split(".")[0]]
        parts = []
        declared = [s for s in self.screens.all if s.path == path]
        shown = [s for s in self.screens.all if s.component and self.symbols[s.component].path == path]
        if len(declared) > 1:
            parts.append(f"Decides which component belongs to which address, for {len(declared)} pages")
        elif shown:
            parts.append(f"Shows the page{'s' if len(shown) > 1 else ''} {_list([f'`{s.address}`' for s in shown], 3)}")
        here = [r for r in self.b.routes if r.path == path]
        handled = [r for r in self.b.routes if r.path != path and r.handler and self.symbols[r.handler].path == path]
        for verb, routes in (("Answers", [r for r in here if r.handler and self.symbols[r.handler].path == path]),
                             ("Declares", [r for r in here if not r.handler or self.symbols[r.handler].path != path]), ("Handles", handled)):
            if routes:
                parts.append(f"{verb} {_list([f'`{self.name(r)}`' for r in routes], 3)}")
        guards = Counter(g for found in self.guards.values() for g in found if self.symbols[g].path == path and self.b.named(g))
        if guards:
            parts.append(f"Holds {_list([f'`{self.symbols[g].name}`' for g in guards], 4)}, which {'run' if len(guards) > 1 else 'runs'} before the handler of {_count(max(guards.values()), 'request')}")
        stored = self.stored.get(path)
        if stored:
            parts.append(f"Describes how {_list([f'`{m}`' for m in stored], 4)} {'is' if len(stored) == 1 else 'are'} stored")
        ops = [op for op in self.ops if op.path == path and op.target] + [op for s in shown for op, _ in self.screens.data(s)]
        reads = {f"`{o.target}`": None for o in ops if o.action in ("read", "query")}
        changes = {f"`{o.target}`": None for o in ops if o.action in ("write", "delete")}
        kinds = (("reads and changes", [t for t in reads if t in changes]), ("reads", [t for t in reads if t not in changes]), ("changes", [t for t in changes if t not in reads]))
        data = [f"{verb} {_list(names, 4)}" for verb, names in kinds if names]
        if data:
            both = ", ".join(data) + " in the database"
            parts.append(both[0].upper() + both[1:])
        if not parts:
            names = [s.name for s in self.symbols.values() if s.path == path and s.kind in ("function", "class") and s.name != "default" and "." not in s.id.split("::")[1]]
            shows = {e.dst for e in self.project.edges if e.kind == "renders"}
            pieces = [n for n in names if f"{path}::{n}" in shows]
            if pieces:
                parts.append(f"The component{'s' if len(pieces) > 1 else ''} {_list([f'`{n}`' for n in pieces], 4)}")
            elif names:
                parts.append(f"Holds {_list([f'`{n}`' for n in names], 4)}")
        by = sorted(self.used[path])
        if not by and self.part(path) in ("Components", "Logic and helpers") and self.forgotten(path):
            parts.append("Nothing was found that uses it")
        if by and not shown and not here:
            parts.append(f"Used by `{self.b.short(by[0])}`" if len(by) == 1 else f"Used by {len(by)} files")
        return ". ".join(parts) + "." if parts else ""

    def forgotten(self, path: str) -> bool:
        """No other file even mentions its name. Only for JavaScript, where every use needs an import."""
        name = re.sub(r"(?:/index)?\.[cm]?[jt]sx?$", "", path).rsplit("/", 1)[-1]
        if self.space.files[path].language not in ("javascript", "typescript") or re.fullmatch(r"index|main|server|app|worker|sw|instrumentation.*", name, re.IGNORECASE):
            return False
        text = " ".join(t for p, t in self.space.configs.items() if p.endswith("package.json"))
        return name not in text and not any(name in self.parts.code(p) for p in self.space.files if p != path)

    @cached_property
    def stored(self) -> dict[str, list[str]]:
        """The models that a file describes."""
        targets = {o.target for o in self.ops if o.target}
        found: dict[str, list[str]] = defaultdict(list)
        for symbol in self.symbols.values():
            if symbol.kind == "class" and symbol.name in targets and not is_test(symbol.path):
                found[symbol.path].append(symbol.name)
        for path, facts in self.space.files.items():
            if facts.language in ("javascript", "typescript") and not is_test(path):
                found[path] += [m for m in dict.fromkeys(MODEL.findall(self.parts.code(path))) if m in targets]
        return {path: names for path, names in found.items() if names}

    def first(self) -> list[dict]:
        """Where to begin reading, each with a reason that the map gives."""
        used, found = self.used, {}

        def add(path: str, line: int, why: str) -> None:
            if not is_test(path) and path not in self.b.ready_made:
                found.setdefault(path, {"path": path, "line": line, "text": why})

        screens = self.screens.known
        for screen in [s for s in screens if s.address == "/"][:1]:
            add(self.symbols[screen.component].path, self.symbols[screen.component].line, "The first page that a visitor sees.")
        declared = Counter(s.path for s in self.screens.all).most_common(1)
        if declared and declared[0][1] > 1:
            add(declared[0][0], min(s.line for s in self.screens.all if s.path == declared[0][0]), "The list of all pages and their addresses.")
        mounted = Counter(r.mounts[0][0] for r in self.routes if r.mounts).most_common(1)
        if mounted:
            add(mounted[0][0], min(r.mounts[0][1] for r in self.routes if r.mounts and r.mounts[0][0] == mounted[0][0]), "The server starts here and puts its parts together.")
        for path, number in Counter(r.path for r in self.routes).most_common(1):
            add(path, min(r.line for r in self.routes if r.path == path), f"It declares {_count(number, 'request')}.")
        for guard, number in Counter(g for found_ in self.guards.values() for g in found_ if self.b.named(g)).most_common(1):
            add(self.symbols[guard].path, self.symbols[guard].line, f"`{self.symbols[guard].name}` runs before {_count(number, 'request')}.")
        for path, number in Counter(o.path for o in self.ops if not SCRIPT.search(o.path)).most_common(1):
            if number > 1:
                add(path, min(o.line for o in self.ops if o.path == path), f"It works with the database in {number} places.")
        busy = max(screens, key=lambda s: len(self.needs(s)), default=None)
        if busy and len(self.needs(busy)) > 1:
            add(self.symbols[busy.component].path, self.symbols[busy.component].line, f"The page `{busy.address}` is connected with {len(self.needs(busy))} tables or requests.")
        used = {path: {u for u in users if u not in self.b.ready_made} for path, users in used.items()}
        for path in sorted((p for p in used if p in self.space.files and p not in self.b.ready_made and self.space.files[p].language), key=lambda p: (-len(used[p]), p))[:1]:
            if len(used[path]) > 2:
                add(path, 1, f"{len(used[path])} other files need it.")
        return list(found.values())[:7]

    @staticmethod
    def name(route) -> str:
        return f"{route.method} {route.pattern}"

    @staticmethod
    def of_next(screen: Screen) -> bool:
        return bool(re.search(r"(?:^|/)(?:app/(?:.*/)?page|pages/.+)\.[cm]?[jt]sx?$", screen.path)) and screen.line >= 1


def _paragraphs(text: str) -> Iterator[tuple[str, int]]:
    """The running text at the beginning of a README: no headings, lists, tables, code or pictures."""
    lines, block, begin, fenced, headings, introduces = text[:BEGINNING].split("\n"), [], 0, False, 0, True
    for number, line in enumerate([*lines, ""], 1):
        if re.match(r"\s*(?:```|~~~)", line):
            fenced, block = not fenced, []
            continue
        # Every pattern has a limit, so that thousands of open brackets can't keep the computer busy.
        plain = re.sub(r"!\[[^\[\]]{0,300}\]\([^()]{0,500}\)|<!--.{0,500}?-->|<[^<>]{1,300}>", "", line)  # pictures and HTML
        plain = re.sub(r"\[([^\[\]]{0,300})\]\([^()]{0,500}\)", r"\1", plain)  # a link keeps its words
        plain = re.sub(r"^\s*>+\s?", "", plain)  # many put one line about the project into a quotation
        plain = re.sub(r"\*\*|__|(?<!\w)[*_](?=\w)|(?<=\w)[*_](?!\w)", "", plain).strip()
        if fenced or not plain or re.match(r"#|[-*+|=]|\d+[.)]\s|\[!", plain):
            whole = " ".join(block)
            if introduces and len(whole) >= 40 and len(whole.split()) >= 7 and whole[-1] not in ":-–" and not POINTER.match(whole):
                yield whole, begin
            block = []
            if not fenced and plain.startswith("#"):
                headings += 1
                introduces = not USAGE.search(plain) and headings <= 2 or bool(re.search(r"\b(?:about|overview|introduction|description|what)\b", plain, re.IGNORECASE))
            continue
        begin = begin if block else number
        block.append(plain)


def _titled(code: str, path: str, title: re.Match | None, description: re.Match | None, group: int | None) -> Iterator[tuple[str, str, int]]:
    """A title and a description, if the author changed them."""
    named = title and title.group(group or 1).strip()
    words = description and description.group(2).strip()
    first = next((m for m in (description if words and not TEMPLATE.search(words) else None, title) if m), None)
    if first:
        kept = [t for t in (named, words) if t and not TEMPLATE.search(t)]
        yield ": ".join(kept), path, code.count("\n", 0, first.start()) + 1


def _json(text: str) -> dict:
    try:
        found = json.loads(text)
    except (ValueError, RecursionError):
        return {}
    return found if isinstance(found, dict) else {}


def _area(pattern: str) -> str:
    """`/api/orders/:id` → `orders`"""
    return next((p for p in pattern.split("/") if p and p != "api" and not re.match(r"v\d+$|[:{<*\[(]", p)), "")


def _count(number: int, one: str) -> str:
    return f"{number} {one}{'' if number == 1 else 's'}"


def _list(names: list[str], most: int) -> str:
    shown = [*names[: most - 1], f"{len(names) - most + 1} more"] if len(names) > most else names
    return shown[0] if len(shown) == 1 else f"{', '.join(shown[:-1])} and {shown[-1]}"
