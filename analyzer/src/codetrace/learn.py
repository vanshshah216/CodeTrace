"""What someone can learn from this project: the ideas behind it, its design as a system, and each file in plain words.

The lessons are written by hand in ideas.json. This module finds out which of them the project uses, and where.
A missing idea is only called a gap if the project gives a reason to need it. Nothing here comes from an AI.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Iterator
from dataclasses import asdict, dataclass, field
from functools import cached_property
from importlib.resources import files

from tree_sitter import Node

from .analyze import Workspace
from .discover import is_test, ready_made
from .guide import OLD, SCRIPT, Guide, _count, _list
from .open_questions import OpenQuestion
from .questions import Evidence
from .study import LOGIN, OTHERS
from .syntax import parse
from .walk import CALLS, FUNCTIONS, VALUES, Walk, _arguments, _owner, _text

LESSONS = json.loads((files("codetrace") / "ideas.json").read_text("utf-8"))
IDEAS = {lesson["id"]: lesson for lesson in LESSONS["ideas"]}
PLACES = 4  # shown for one idea
MOST_STEPS = 60_000  # sentences for a whole project

# Ideas that the walk through the code finds. `{files}` becomes "12 files".
WALKED = {
    "async": "The code waits for something with `await` in {files}.",
    "callbacks": "Functions are handed over to other functions in {files}.",
    "lists": "Lists are worked through with `map`, `filter` and the like in {files}.",
    "unpacking": "Several values are taken out of an object at once, or copied with `...`, in {files}.",
    "missing": "There is a plan for values that may be missing in {files}.",
    "errors": "Errors are caught or raised on purpose in {files}.",
    "types": "The code says what its values look like in {files}.",
    "classes": "Classes are defined in {files}.",
    "decorators": "Lines with an `@` change what the function or class below them does in {files}.",
    "components": "The pages are put together from components, which are used in {files}.",
    "state": "Components remember something with `useState` in {files}.",
    "effects": "Something runs after the page is drawn, with `useEffect`, in {files}.",
    "forms": "Forms are handled in {files}.",
    "shared-state": "Data is shared between components in {files}.",
    "passwords": "Passwords are hashed or checked in {files}.",
    "orm": "The code talks to the database through a library in {files}.",
}
# Ideas that show in the packages a project imports, or in certain words of its code.
SIGNS: dict[str, tuple[set[str], str, str]] = {
    "realtime": ({"socket.io", "socket.io-client", "ws", "pusher", "pusher-js", "ably", "flask_socketio", "channels", "sockjs-client"},
                 r"\.channel\(\s*[\"'`]|new WebSocket\(|\.websocket\(|new EventSource\(|\bSimpMessagingTemplate\b", "Messages travel over an open connection in {files}."),
    "uploads": ({"multer", "formidable", "cloudinary", "busboy", "express-fileupload", "uploadthing"},
                r"\.storage\s*\.from\(|\bUploadFile\b|\bMultipartFile\b|type=[\"']file[\"']|\brequest\.files\b", "The project takes in files of its users in {files}."),
    "validation": ({"zod", "joi", "yup", "express-validator", "celebrate", "ajv", "pydantic", "marshmallow", "wtforms", "flask_wtf", "class-validator", "valibot"},
                   r"@Valid\b|@Validated\b|\.is_valid\(\)", "Incoming data is checked with a library in {files}."),
    "limits": ({"express-rate-limit", "rate-limiter-flexible", "@upstash/ratelimit", "slowapi", "flask_limiter", "express-slow-down"},
               r"(?i:rate.?limit)|status(?:Code)?(?:\(|:\s*|=)\s*429\b", "Something limits how often a visitor may ask in {files}."),
    "cors": ({"cors", "flask_cors"}, r"\bCORSMiddleware\b|@CrossOrigin\b|Access-Control-Allow-Origin|\bCorsRegistry\b|\.cors\(", "The server decides which other websites may read its answers in {files}."),
    "cache": ({"redis", "ioredis", "@upstash/redis", "node-cache", "lru-cache", "flask_caching", "swr", "@tanstack/react-query", "react-query", "cachetools"},
              r"\brevalidate(?:Path|Tag)?\b|\bunstable_cache\b|@Cacheable\b|@lru_cache\b|\bCache-Control\b|[\"']use cache[\"']", "Answers are kept for the next time in {files}."),
    "queues": ({"bull", "bullmq", "bee-queue", "celery", "rq", "amqplib", "kafkajs", "node-cron", "agenda", "inngest", "apscheduler"},
               r"\bBackgroundTasks\b|@Async\b|@Scheduled\b", "Some work is done later or on the side in {files}."),
    "failures": ({"axios-retry", "p-retry", "tenacity", "opossum", "backoff"},
                 r"\bAbortSignal\.timeout\b|\btimeout\s*[:=]\s*\d|\b(?:max_?)?retr(?:y|ies)\s*[:=]\s*\d|\bnew AbortController\b|@Retryable\b|@CircuitBreaker\b",
                 "The code gives up after a time or tries again in {files}."),
    "watching": ({"winston", "pino", "morgan", "@sentry/nextjs", "@sentry/react", "@sentry/node", "sentry_sdk", "loguru", "prom-client", "@vercel/analytics", "structlog"},
                 r"\blogging\.getLogger\b|\bLoggerFactory\.getLogger\b|@Slf4j\b|[\"'`]/(?:api/)?health(?:z|check)?[\"'`]", "The project writes down how it is doing in {files}."),
    "transactions": (set(), r"\$transaction\(|\bstartSession\(|\bwithTransaction\(|@Transactional\b|\btransaction\.atomic\b|\bbegin_nested\(|\bBEGIN;|\bsequelize\.transaction\(",
                     "Several changes are joined, so that all or none of them count, in {files}."),
    "indexes": (set(), r"\bindex:\s*true\b|\bunique:\s*true\b|@@index\b|@@unique\b|\bindex\s*=\s*True\b|\bunique\s*=\s*[Tt]rue\b|@Index\b|CREATE (?:UNIQUE )?INDEX|\bUniqueConstraint\b|\.index\(\s*\{",
                "Fields that are searched or must be unique are marked in {files}."),
    "relations": (set(), r"\bref:\s*[\"'`]\w|\bForeignKey\b|\brelationship\(|@(?:OneToMany|ManyToOne|ManyToMany|OneToOne)\b|@relation\(|\.(?:hasMany|belongsTo|hasOne|belongsToMany)\(|\.populate\(|\.references\(\s*\(",
                  "One thing points to another in {files}."),
    "pages": (set(), r"\.limit\(|\.skip\(|\.offset\(|\.range\(|\bPageable\b|\.paginate\(|\btake:\s", "Only a part of a long list is loaded in {files}."),
    "permissions": (set(), r"\bisAdmin\b|\bis_admin\w*\b|\bis_superuser\b|\bhasRole\b|\bhasAuthority\b|@PreAuthorize\b|\brole\s*[!=]==?|\bpermission_required\b|\bowner_id\s*[!=]=",
                    "The code asks for a role or an owner in {files}."),
    "login": ({"next-auth", "passport", "flask_login", "jsonwebtoken", "jwt", "jose", "@clerk/nextjs", "@auth0/nextjs-auth0", "@supabase/auth-helpers-nextjs", "@react-oauth/google"},
              r"\.auth\.(?:signIn\w*|signUp|getUser|getSession|signOut)\(|\bsignInWithEmailAndPassword\(|\bOAuth2PasswordBearer\b|\bSecurityFilterChain\b", "The login is handled in {files}."),
    "injections": (set(), r"\bdangerouslySetInnerHTML\b|\.innerHTML\s*=|\|\s*safe\b|\bMarkup\(|\bescapeHtml\b|\bDOMPurify\b|(?i:\bsanitize\w*\()|\.(?:query|execute|raw)\(\s*[\"'`](?:SELECT|INSERT|UPDATE|DELETE)\b",
                   "Text is built into a page, a mail or a query in {files}. Look closely where it comes from."),
    "waiting": (set(), r"\bset(?:Is)?(?:Loading|Pending|Submitting|Fetching)\b|<Suspense\b|\bis(?:Loading|Pending|Fetching)\b", "The page shows that something is still loading in {files}."),
    "dependencies": (set(), r"\bDepends\(|@Autowired\b|@RequiredArgsConstructor\b|@Injectable\b|\bContainer\.get\(", "Functions or classes are given what they need in {files}."),
}
FIREBASE = {"firebase", "firebase/firestore", "firebase/database"}
LAYERS = (("receives requests", re.compile(r"(?:^|/)(?:controllers?|routes|routers?|views|web|endpoints)(?:/|\.\w+$)|Controller\.java$", re.IGNORECASE)),
          ("holds the rules", re.compile(r"(?:^|/)(?:services?|usecases?|crud)(?:/|\.\w+$)|Service(?:Impl)?\.java$|\.service\.[jt]s$", re.IGNORECASE)),
          ("knows the data", re.compile(r"(?:^|/)(?:repositor(?:y|ies)|models?|dao|entities)(?:/|\.\w+$)|Repository\.java$", re.IGNORECASE)))
LOOPS = {"for_statement", "for_in_statement", "enhanced_for_statement", "while_statement", "do_statement"}
EACH = {"map", "forEach", "flatMap", "filter", "reduce", "some", "every", "find"}
SEARCHES = {"find", "findIndex", "includes", "indexOf", "filter", "some"}

# What can be said about each part of a system. The first sentence is computed.
FAILS = {
    "browser": "If a script breaks, only this one visitor notices it at first. That is why errors in browsers often stay unknown.",
    "server": "If it stops, no request is answered. Pages that are already open stay visible, but nothing new can be loaded or saved.",
    "database": "If it is gone, almost nothing works. So it needs backups, and somebody has to try once whether they can be read again.",
    "service": "If it is slow, your visitors wait too, unless your code gives up after a time.",
    "memory": "After each restart or release, it is empty.",
}
GROWS = {
    "browser": "Each visitor brings their own computer, so it grows by itself. You only have to deliver the files, and a CDN can do that.",
    "server": "Several copies can share the work behind a load balancer, as long as none of them keeps something that the others need.",
    "database": "It is usually the first part that reaches its limit. Indexes and fewer queries come first, then a cache, then copies for reading.",
    "service": "Most services limit how much you may send. Look up the limit of your plan.",
    "memory": "Each copy of the server has its own, so they don't agree. A shared store such as Redis solves that.",
}


@dataclass
class Idea:
    text: list[str] = field(default_factory=list)
    places: list[Evidence] = field(default_factory=list)


class Learn:
    def __init__(self, guide: Guide):
        self.guide, self.study, self.b, self.space, self.project = guide, guide.study, guide.b, guide.space, guide.project
        self.copied = ready_made(self.space.files)
        self.own = [p for p in self.space.files if not is_test(p) and p not in self.copied and not OLD.search(p)]
        self.steps, self.walked = walks(self.space)
        self.repeated, self.nested = self.loops()
        self.found: dict[str, Idea] = {}
        self.next: dict[str, Idea] = {}

    def build(self) -> dict:
        self.look()
        self.reasons()
        ideas = [{"id": name, "state": "found" if name in self.found else "next", "text": idea.text, "evidence": [asdict(e) for e in idea.places[:PLACES]]}
                 for name in IDEAS for idea in [self.found.get(name) or self.next.get(name)] if idea]
        return {"ideas": ideas, "design": {"things": self.things(), "parts": self.parts(), "tight": self.tight(), "busiest": self.busiest()}}

    def questions(self) -> list[OpenQuestion]:
        """After `build`. Only about ideas that this project uses or could need."""
        return [self.study.points("idea", 2, ask, [f"Idea: {IDEAS[name]['title']}"]) for name in IDEAS if name in self.found or name in self.next for ask in IDEAS[name]["ask"]]

    # --- what is there --------------------------------------------------

    @cached_property
    def stored(self) -> list:
        """What the code does with things in the database. First the code that runs for visitors, then scripts that fill the database.
        With MyBatis, only the class with the queries is known, and not the table."""
        return sorted((op for op in self.guide.ops if op.target and op.api != "MyBatis"), key=lambda op: bool(SCRIPT.search(op.path)))

    def add(self, name: str, text: str, places: Iterable[Evidence] = ()) -> None:
        idea = self.found.setdefault(name, Idea())
        idea.text.append(text)
        idea.places += [p for p in places if all((p.path, p.line) != (o.path, o.line) for o in idea.places)]

    def look(self) -> None:
        for name, sentence in WALKED.items():
            places = [(path, line) for path, line in self.walked.get(name, []) if path in self.owned]
            if places:
                self.add(name, sentence.format(files=_count(len(places), "file")), (self.b.at(*p) for p in self.best(places)))
        for name in SIGNS:
            self.sign(name)
        for look in (self.look_modules, self.look_pages, self.look_server, self.look_data, self.look_design, self.look_work):
            look()

    def sign(self, name: str) -> None:
        packages, words, sentence = SIGNS[name]
        pattern, places = re.compile(words), {}
        for package in packages:
            for path, line in self.guide.packages.get(package, {}).items():
                if path in self.owned:
                    places.setdefault(path, line.line)
        for path in self.own:
            match = pattern.search(self.guide.parts.code(path))
            if match and (path not in places or name in ("login", "limits", "cache")):  # a use says more than an import
                places[path] = self.guide.parts.code(path).count("\n", 0, match.start()) + 1
        if places:
            self.add(name, sentence.format(files=_count(len(places), "file")), (self.b.at(*p) for p in self.best(list(places.items()))))

    def best(self, places: list[tuple[str, int]]) -> list[tuple[str, int]]:
        """Pages and handlers first: these are the files that an interview is about."""
        return sorted(places, key=lambda p: (p[0] not in self.central, bool(SCRIPT.search(p[0])), -self.users(p[0]), p))[:PLACES]

    def users(self, path: str) -> int:
        """How many files need this one."""
        return len(self.guide.used.get(path, ()))

    @cached_property
    def owned(self) -> set[str]:
        return set(self.own)

    @cached_property
    def central(self) -> set[str]:
        symbols = self.b.symbols
        return {symbols[i].path for i in [*(r.handler for r in self.guide.routes), *(s.component for s in self.guide.screens.known)] if i in symbols}

    def look_modules(self) -> None:
        used = sorted((p for p in self.own if self.users(p)), key=lambda p: (-self.users(p), p))
        if used:
            self.add("modules", f"The project has {_count(len(self.space.files), 'file')} of code. Most others use `{self.b.short(used[0])}`: {_count(self.users(used[0]), 'file')}.",
                     (self.b.at(*p) for p in self.best([p for p in self.walked.get("modules", []) if p[0] in self.owned])[:2]))
        if self.nested:
            places = [self.b.at(path, line) for path, line in self.nested[:PLACES]]
            self.add("complexity", f"A loop or a search runs inside another loop in {_count(len({p.path for p in places}), 'place')}. Ask yourself how long both lists can get.", places)

    def look_pages(self) -> None:
        screens = self.guide.screens
        if screens.all:
            self.add("routing", f"The project has {_count(len(screens.all), 'page')}, such as {_list([f'`{s.address}`' for s in screens.all], 4)}.", [self.b.at(s.path, s.line) for s in screens.all[:2]])
        by_file = [s for s in screens.known if self.guide.of_next(s)]
        inside = [s for s in by_file if self.study.in_browser(s)]
        if by_file and re.search(r"(?:^|/)app/", by_file[0].path):
            rest = len(by_file) - len(inside)
            self.add("rendering", f"Of {_count(len(by_file), 'page')}, {len(inside)} also run in the browser, because their file says `\"use client\"`. {rest} {'is' if rest == 1 else 'are'} drawn on the server.",
                     [self.b.at(s.path, 1) for s in (*inside[:1], *[s for s in by_file if s not in inside][:1])])
        elif screens.all and not by_file:
            self.add("rendering", "The pages are put together in the browser: it gets an almost empty page first, then the code, and then the data.", [self.b.at(screens.all[0].path, screens.all[0].line)])

    def look_server(self) -> None:
        routes, calls = self.guide.routes, [c for c in self.project.http_calls if not is_test(c.path)]
        if routes or calls:
            text = [f"answers {_count(len(routes), 'request')}"] if routes else []
            text += [f"sends requests in {_count(len(calls), 'place')}"] if calls else []
            self.add("http", f"The project {' and '.join(text)}.", [*(self.b.at(r.path, r.line) for r in routes[:2]), *(self.b.at(c.path, c.line) for c in calls[:2])])
        if routes:
            methods = Counter(r.method for r in routes)
            self.add("rest", f"The addresses of the server by method: {_list([f'`{m}` ({n})' for m, n in methods.most_common()], 6)}.", [self.b.at(r.path, r.line) for r in routes[:3]])
        login = next((r for r in routes if r.method == "POST" and LOGIN.search(r.pattern)), None)
        if login and "login" not in self.found:
            self.add("login", f"`{self.guide.name(login)}` logs people in. Know how the browser proves afterwards who is asking.", [self.b.at(login.path, login.line)])
        guards = Counter(g for found in self.guide.guards.values() for g in found if self.b.named(g))
        if guards:
            self.add("middleware", f"{_list([f'`{self.b.symbols[g].name}`' for g, _ in guards.most_common()], 4)} {'runs' if len(guards) == 1 else 'run'} before the function that answers.",
                     [self.b.of(g) for g, _ in guards.most_common(3)])
        for path in self.guide.before_all:
            self.add("middleware", f"`{self.b.short(path)}` runs before pages and requests.", [self.b.at(path, 1)])
        used = [(p, n) for p, n in self.walked.get("middleware", []) if p in self.owned]
        if used and "middleware" not in self.found:
            self.add("middleware", "Requests go through functions before they reach the one that answers.", (self.b.at(*p) for p in self.best(used)))
        plain = [p for p in self.own if not re.search(r"(?:^|/)(?:(?:route|page|layout)\.[jt]sx?|__init__\.py)$", p)]
        layers = [(name, [p for p in plain if pattern.search(p)]) for name, pattern in LAYERS]
        layers = [(name, paths) for name, paths in layers if paths]
        if len(layers) > 1:
            self.add("layers", f"The code is divided by its job: {'; '.join(f'`{self.b.short(paths[0])}` {name}' for name, paths in layers)}.", [self.b.at(paths[0], 1) for _, paths in layers])
        if self.guide.settings:
            names = sorted(self.guide.settings, key=lambda n: (-len(self.guide.settings[n]), n))
            self.add("settings", f"The code reads {_count(len(names), 'setting')} from outside, such as {_list([f'`{n}`' for n in names], 4)}.", [next(iter(self.guide.settings[n].values())) for n in names[:3]])
            secret = next((t for t in self.space.tools if re.search(r"(?:^|/)\.env(?:\.\w+)?$", t)), None)
            if secret:
                self.add("settings", f"`{secret}` is part of what you uploaded. Make sure that it isn't in Git.")

    def look_data(self) -> None:
        names = Counter(op.target for op in self.stored)
        if names:
            first = {op.target: op for op in reversed(self.stored)}
            self.add("models", f"The project stores {_list([f'`{n}`' for n, _ in names.most_common()], 6)}.", [self.b.at(first[n].path, first[n].line) for n, _ in names.most_common(3)])
        if self.repeated:
            op, _ = self.repeated[0]
            self.add("loops", f"In {_count(len(self.repeated), 'place')}, the database is asked inside a loop, such as for `{op.target}` in `{self.b.short(op.path)}`. This runs again for each entry.",
                     [self.b.at(op.path, op.line) for op, _ in self.repeated[:PLACES]])

    def look_design(self) -> None:
        parts = [p["name"] for p in self.parts() if p["id"] != "memory"]
        if len(parts) > 1:
            self.add("parts", f"These parts were found: {_list([p[:1].lower() + p[1:] for p in parts], 6)}.")
        if self.remembered:
            name, place = self.remembered[0]
            self.add("scaling", f"`{name}` is kept in the memory of one server. A second server wouldn't know what is in it.", [place])
        direct = self.direct
        if direct:
            self.add("row-rules", f"The browser asks the database itself, for example on `{direct[0][0].address}`. What protects the data are the rules in the database, and they can't be seen in this code.",
                     [self.b.at(op.path, op.line) for _, op in direct[:2]])
        firebase = [e for package in FIREBASE for e in self.guide.packages.get(package, {}).values()]
        if firebase and "row-rules" not in self.found:
            self.add("row-rules", "The browser asks Firebase itself. What protects the data are its security rules, and they can't be seen in this code.", firebase[:2])

    def look_work(self) -> None:
        tests = [f["path"] for f in self.project.files if f["test"]]
        if tests:
            self.add("tests", f"The project has {_count(len(tests), 'file')} with tests.", [self.b.at(p, 1) for p in sorted(tests, key=lambda p: -len(self.space.lines(p)))[:2]])
        tools = [t for t in self.space.tools if ".env" not in t]
        if tools:
            self.add("release", f"These files help to build or release the project: {_list([f'`{t}`' for t in tools], 5)}.")

    # --- what this project gives a reason to learn ----------------------

    def reasons(self) -> None:
        for name, reason in self.gaps():
            if name not in self.found and name not in self.next:
                self.next[name] = Idea([reason[0]], list(reason[1]))

    def gaps(self) -> Iterator[tuple[str, tuple[str, list[Evidence]]]]:
        routes, at = self.guide.routes, self.b.at
        change = [r for r in routes if r.method in ("POST", "PUT", "PATCH")]
        if change:
            yield "validation", ((f"{_count(len(change), 'request')} {'brings' if len(change) == 1 else 'bring'} data with {'it' if len(change) == 1 else 'them'}, such as `{self.guide.name(change[0])}`. "
                                 "No library that checks values was found, so know where your code does it."), [at(change[0].path, change[0].line)])
        login = next((r for r in change if LOGIN.search(r.pattern)), None)
        mail = next(self.waits_for_others(), None)
        if login or mail:
            route = login or mail[0]
            yield "limits", (f"Nothing was found that limits how often somebody may call `{self.guide.name(route)}`.", [at(route.path, route.line)])
        for route in routes:
            written = list(dict.fromkeys(op.target for op, _ in self.study.open.operations(route.handler) if op.action in ("write", "delete"))) if route.handler else []
            if len(written) > 1:
                yield "transactions", (f"`{self.guide.name(route)}` can change {_list([f'`{w}`' for w in written], 4)}. Nothing was found that joins these changes, so only half of them may happen.",
                                       [at(route.path, route.line)])
                break
        endless = next(self.study.without_limit(), None)
        if endless:
            yield "pages", (endless.text, endless.evidence)
        if mail:
            route, service, place = mail
            yield "queues", (f"`{self.guide.name(route)}` works with {service} while the visitor waits.", [place])
            yield "failures", (f"The project depends on {service}. Nothing was found that gives up after a time or tries again.", [place])
        if self.stored:
            names = Counter(op.target for op in self.stored if op.action == "read").most_common(1)
            if names:
                yield "indexes", (f"`{names[0][0]}` is read in {_count(names[0][1], 'place')}. No index was found in the code. The database may still have one.", [])
            busy = self.busiest()
            if busy and len(busy["reads"]) > 1:
                yield "cache", (f"Each visit of `{busy['page']}` reads {_list([f'`{r}`' for r in busy['reads']], 5)}. Nothing was found that keeps the answers for the next visitor.", [])
        if routes:
            yield "scaling", (f"The server answers {_count(len(routes), 'request')}. Interviewers like to ask what happens when 100 times as many people come.", [])
            yield "watching", ("Nothing was found that watches the running server, such as a log that is collected or an address for a health check.", [])
        if self.guide.ops or routes:
            yield "numbers", ("Almost every system design interview starts with rough numbers. The page about the system design calculates them with you.", [])
        if not any(f["test"] for f in self.project.files):
            yield "tests", ("No tests were found. Be ready to say what you would test first.", [])
        if not any(".env" not in t for t in self.space.tools):
            yield "release", ("No file was found that builds, tests or releases the project by itself.", [])
        yield "complexity", ("Almost every coding interview asks how much slower your code gets with more data.", [])

    def waits_for_others(self) -> Iterator[tuple]:
        """Requests that work with a service on the internet before they answer."""
        for route in self.guide.routes:
            for fact in self.guide.services(route.handler) if route.handler else ():
                package = re.search(r"`([^`]+)`, which connects", fact.text)
                if package and package.group(1) in OTHERS:
                    yield route, OTHERS[package.group(1)], fact.evidence[0]

    @cached_property
    def direct(self) -> list[tuple]:
        screens = self.guide.screens
        return [(s, op) for s in screens.known if self.study.in_browser(s) for op, _ in screens.data(s) if op.api == "Supabase"]

    @cached_property
    def remembered(self) -> list[tuple[str, Evidence]]:
        """What a server keeps in its own memory: a `Map` or `Set` of the whole file that a request fills."""
        found = {}
        for route in self.guide.routes:
            for symbol in sorted(self.b.reach.must(route.handler)) if route.handler else ():
                if self.b.symbols[symbol].kind == "module":
                    continue
                path = self.b.symbols[symbol].path
                facts, text = self.space.files[path], self.b.reach.text(symbol)
                for (scope, name), value in facts.inits.items():
                    if scope == facts.module_id and value.kind == "creates" and value.name in ("Map", "Set") and re.search(rf"\b{re.escape(name)}\.(?:set|add)\(", text):
                        line = next((n for n, code in enumerate(self.space.lines(path), 1) if re.search(rf"\b{re.escape(name)}\b.*new (?:Map|Set)\b", code)), 1)
                        found.setdefault(name, self.b.at(path, line))
        return list(found.items())

    def loops(self) -> tuple[list[tuple], list[tuple[str, int]]]:
        """Database calls inside loops, and loops inside loops."""
        ops, repeated, nested = defaultdict(list), [], []
        for op in self.guide.ops:
            if op.target and not SCRIPT.search(op.path):
                ops[op.path].append(op)
        for path in self.own:
            calls: dict[int, list[tuple[int, str]]] = defaultdict(list)
            for node, loop in in_loops(self.b.tree(path)):
                line = node.start_point[0] + 1
                name = _text(node.child_by_field_name("function") or node.child_by_field_name("name"))[-60:] if node.type in CALLS else ""
                if node.type in LOOPS or name.rsplit(".", 1)[-1] in SEARCHES and "." in name and not any(o.line == line for o in ops[path]) and _over_list(node):
                    nested.append((path, line))
                if name and ops[path]:
                    calls[line].append((loop, _text(node)[:400]))
            for op in ops[path]:
                loop = next((n for n, text in calls.get(op.line, []) if op.target in text), None)
                if loop:
                    repeated.append((op, loop))
        return repeated, nested

    # --- the project as a system ----------------------------------------

    def things(self) -> list[dict]:
        """What is stored, and which pages and requests read or change it."""
        found: dict[str, dict] = {}

        def note(op, kind: str, name: str) -> None:
            if op.target and op.api != "MyBatis":
                item = found.setdefault(op.target, {"name": op.target, "read": [], "changed": []})
                side = item["changed" if op.action in ("write", "delete") else "read"]
                if {"kind": kind, "name": name} not in side:
                    side.append({"kind": kind, "name": name})

        for screen in self.guide.screens.known:
            for op, _ in self.guide.screens.data(screen):
                note(op, "page", screen.address)
        for route in self.guide.routes:
            for op, _ in self.study.open.operations(route.handler) if route.handler else ():
                note(op, "request", self.guide.name(route))
        for op in self.guide.ops:  # used, but nobody knows from where
            if op.target and op.api != "MyBatis":
                found.setdefault(op.target, {"name": op.target, "read": [], "changed": []})
        ranked = sorted(found.values(), key=lambda t: (-len(t["read"]) - len(t["changed"]), t["name"]))
        return [{**t, "read": t["read"][:12], "changed": t["changed"][:12]} for t in ranked[:30]]

    @cached_property
    def _parts(self) -> list[dict]:
        found = []

        def part(kind: str, name: str, text: str, idea: str, places: Iterable[Evidence] = ()) -> None:
            found.append({"id": kind, "name": name, "text": text, "fails": FAILS[kind], "grows": GROWS[kind], "idea": idea, "evidence": [asdict(e) for e in list(places)[:3]]})

        screens, routes = self.guide.screens.all, self.guide.routes
        sent = [c for c in self.b.calls if c.route]
        if screens or sent:
            does = [f"shows {_count(len(screens), 'page')}"] if screens else []
            does += [f"sends requests to the server in {_count(len(sent), 'place')}"] if sent else []
            part("browser", "The browser", f"It {' and '.join(does)}.{' It also asks the database itself.' if self.direct else ''}", "parts",
                 [self.b.at(p.path, p.line) for p in (*screens[:1], *sent[:1])])
        if routes:
            names = {"express": "Express", "nextjs": "Next.js", "next": "Next.js", "fastapi": "FastAPI", "flask": "Flask", "spring": "Spring", "django": "Django"}
            by = _list(sorted({names.get(r.framework, r.framework) for r in routes}), 3)
            part("server", "The server", f"It answers {_count(len(routes), 'request')} with {by}. The rules of the project belong here, because visitors can't change them.", "scaling", [self.b.at(routes[0].path, routes[0].line)])
        targets, databases = Counter(op.target for op in self.stored), self.guide.databases
        if self.guide.ops or databases:
            read = sum(op.action == "read" for op in self.guide.ops)
            wrote = sum(op.action in ("write", "delete") for op in self.guide.ops)
            does = f"The code reads in {_count(read, 'place')} and changes something in {_count(wrote, 'place')}."
            if not self.guide.ops:
                does = f"The code works with it through {_list(databases, 3)}. Which data it reads and changes wasn't recognised, so begin with the lines below and find it out."
            keeps = f"It keeps {_list([f'`{t}`' for t, _ in targets.most_common()], 5)}. " if targets else ""
            first = [self.b.at(op.path, op.line) for op in (*self.stored, *self.guide.ops)[:1]]
            part("database", f"The database ({_list(databases, 2)})" if databases else "The database", keeps + does, "indexes",
                 first or [places[0] for places in self.guide.stores.values()])
        for name, place in self.remembered[:3]:
            part("memory", f"The memory of the server (`{name}`)", "It keeps data that a request has written, without a database.", "scaling", [place])
        seen = set()
        for package, service in OTHERS.items():
            places = [e for p, e in self.guide.packages.get(package, {}).items() if p in self.owned]
            if places and service not in seen:
                seen.add(service)
                part("service", service[:1].upper() + service[1:], f"The project reaches it with `{package}`. It belongs to somebody else, so you can't repair it.", "failures", places)
        return found

    def parts(self) -> list[dict]:
        return self._parts

    @cached_property
    def visited(self) -> set[str]:
        """Every function that a request or a page might run. The others are for tests, scripts and the command line."""
        starts = [*(r.handler for r in self.guide.routes), *(s.component for s in self.guide.screens.known)]
        return {symbol for start in starts if start for symbol in self.b.reach.may(start).symbols}

    def for_visitors(self, path: str, line: int) -> bool:
        return not self.visited or any(op.caller in self.visited for op in self.guide.ops if (op.path, op.line) == (path, line))

    def tight(self) -> list[dict]:
        """What gets slow or breaks first when many people come. Only what the code shows."""
        found = []

        def add(title: str, text: str, better: str, idea: str, places: Iterable[Evidence]) -> None:
            found.append({"title": title, "text": text, "better": better, "idea": idea, "evidence": [asdict(e) for e in list(places)[:3]]})

        endless = [f for f in self.study.without_limit() if self.for_visitors(f.evidence[0].path, f.evidence[0].line)]
        if endless:
            rest = len(endless) - 1
            more = f" {_count(rest, 'other function')} {'does' if rest == 1 else 'do'} the same." if rest else ""
            add("Everything is loaded at once", f"{endless[0].text}{more} That works with a hundred entries, and gets slower with each new one.", "Load a page of 20, and the next 20 when somebody wants them.",
                "pages", [f.evidence[0] for f in endless])
        for op, loop in [(op, loop) for op, loop in self.repeated if self.for_visitors(op.path, op.line)][:3]:
            thing = "" if op.api == "MyBatis" else f" for `{op.target}`"
            add("A query inside a loop", f"For each round of the loop in line {loop}, `{self.b.short(op.path)}` asks the database{thing}. With 100 entries, that is 100 trips.",
                "Collect the ids first and ask once for all of them, or let the database do it in one step.", "loops", [self.b.at(op.path, loop), self.b.at(op.path, op.line)])
        busy = self.busiest()
        if busy and len(busy["reads"]) > 2:
            add("The busiest page", f"Each visit of `{busy['page']}` reads {_list([f'`{r}`' for r in busy['reads']], 6)}.",
                "Start queries that don't need each other at the same time. Keep what rarely changes in a cache.", "cache", [Evidence(**e) for e in busy["evidence"]])
        for name, place in self.remembered[:2]:
            add("Data in the memory of one server", f"`{name}` is empty after a restart, and a second server has its own.", "Keep it in the database or in a shared store such as Redis.", "scaling", [place])
        waits = next(self.waits_for_others(), None)
        if waits:
            route, service, place = waits
            add("Waiting for somebody else", f"`{self.guide.name(route)}` works with {service} before it answers. If that takes ten seconds, the visitor waits ten seconds.",
                "Set a time limit, or put the work into a queue and answer at once.", "queues", [place])
        return found[:8]

    def busiest(self) -> dict | None:
        """The page that reads the most different things."""
        screens, found = self.guide.screens, []
        for screen in screens.known:
            reads: dict[str, object] = {op.target: op for op, _ in screens.data(screen) if op.action == "read" and op.target}
            for call, _ in screens.sends(screen):
                route = next((r for r in self.guide.routes if r.id == call.route), None)
                for op, _ in self.study.open.operations(route.handler) if route and route.handler and route.method == "GET" else ():
                    if op.action == "read" and op.target:
                        reads.setdefault(op.target, op)
            found.append((len(reads), screen, reads))
        number, screen, reads = max(found, key=lambda f: (f[0], f[1].address == "/", -len(f[1].address)), default=(0, None, {}))
        if not number:
            return None
        return {"page": screen.address, "reads": list(reads), "requests": len({c.route for c, _ in screens.sends(screen)}), "evidence": [asdict(self.b.at(op.path, op.line)) for op in list(reads.values())[:3]]}


def in_loops(root: Node) -> Iterator[tuple[Node, int]]:
    """Calls and loops that run once for each round of a loop, with the line of that loop. Not what a click does later."""
    waiting: list[tuple[Node, int]] = [(root, 0)]
    while waiting:
        node, loop = waiting.pop()
        if loop and (node.type in CALLS or node.type in LOOPS):
            yield node, loop
        if node.type in FUNCTIONS | VALUES:
            call = node.parent.parent if node.parent is not None and node.parent.type in ("arguments", "argument_list") else None
            each = call is not None and call.type in CALLS and _text(call.child_by_field_name("function"))[-12:].rsplit(".", 1)[-1] in EACH
            loop = call.start_point[0] + 1 if each else 0
        body = node.child_by_field_name("body") if node.type in LOOPS else None
        for child in reversed(node.named_children):
            waiting.append((child, node.start_point[0] + 1 if body is not None and child.start_byte == body.start_byte and child.end_byte == body.end_byte else loop))


def _over_list(call: Node) -> bool:
    """`users.find((u) => …)` walks through a list. `User.find({…})` asks a database, and `text.includes("a")` looks at one text."""
    first = next(iter(_arguments(call)), None)
    return first is not None and first.type in VALUES and _owner(call) is not None


PRETENDED = re.compile(r"\b(?:when|given|verify|doReturn|mock\w*|patch|spyOn)\(")  # a test that only says what the database would answer
LOCAL = re.compile(r"^(?:https?:)?//(?:(?:localhost|127\.0\.0\.1)(?::\d+)?)?")  # where the server runs while one is building


def walks(space: Workspace) -> tuple[dict[str, list[dict]], dict[str, list[tuple[str, int]]]]:
    """Each file in plain words, and where each idea appears first in each file."""
    data, requests, routes = defaultdict(dict), defaultdict(dict), defaultdict(lambda: defaultdict(list))
    for op in space.project.db_ops:
        if op.target and not OLD.search(op.path) and not (is_test(op.path) and PRETENDED.search(space.lines(op.path)[op.line - 1])):
            data[op.path].setdefault(op.line, (op.action, op.target))
    for call in space.project.http_calls:
        if call.url:
            requests[call.path].setdefault(call.line, f"`{call.method} {LOCAL.sub('', call.url) or '/'}`")
    for route in space.project.routes:
        name = space.project.symbols[route.handler].name if route.handler in space.project.symbols else ""
        routes[route.path][route.line].append((f"`{route.method} {route.pattern}`", f"`{name}`" if name.isidentifier() else "the function here"))
    steps, where, left = {}, defaultdict(list), MOST_STEPS
    copied = ready_made(space.files)
    for path in sorted(space.files, key=lambda p: (is_test(p), p in copied, p)):
        walk = Walk(path, parse(path, space.sources[path].decode("utf-8", "replace")), space.lines(path), space.safe_lines(path), _finder(space, path))
        walk.data, walk.requests, walk.routes = data[path], requests[path], routes[path]
        steps[path] = walk.build()[:left]
        left -= len(steps[path])
        for idea, line in walk.used.items():
            where[idea].append((path, line))
    return steps, where


def _finder(space: Workspace, path: str) -> Callable[[str], str | None]:
    """Which file of the project an import means."""
    find = {"python": space.resolver.find_python, "java": None}.get(space.files[path].language, space.resolver.find_js)
    return (lambda module: find(path, module)) if find else (lambda module: None)
