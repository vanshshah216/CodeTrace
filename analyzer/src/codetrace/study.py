"""What a project gives to talk about besides its facts: technologies, system design, weak points and the introduction.

The lessons and the points of a good answer are written by hand, so nothing here is made up by an AI.
Which of them fit is computed from the code.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from importlib.resources import files

from .discover import is_test
from .model import Route
from .open_questions import Fact, OpenBuilder, OpenQuestion
from .parts import Parts
from .questions import FUNCTIONS, WRITES, Evidence
from .redact import redact
from .syntax import balanced
from .web import NO_ROUTE

LESSONS = json.loads((files("codetrace") / "lessons.json").read_text("utf-8"))
LOGIN = re.compile(r"log-?in|sign-?in|access-token|/token\b|authenticate", re.IGNORECASE)
# Requests that have to work without a login, so a missing check is no weakness.
FOR_ALL = re.compile(LOGIN.pattern + r"|sign-?up|register|registration|log-?out|sign-?out|forg[eo]t|(?:reset|recover)-?password|password-?(?:reset|recover)"
                     r"|auth/(?:google|github|facebook|apple)", re.IGNORECASE)
PEOPLE = re.compile(r"user|account|role|token|session", re.IGNORECASE)
# A line that reads a whole table, and words that show that the function limits it after all.
READS_ALL = re.compile(r"\.(?:find|findAll|findMany|all)\(\s*(?:\{\s*\})?\s*\)")
ONLY_SOME = re.compile(r"\.(?:limit|range|single|maybeSingle|eq|in|match|is|contains|textSearch)\(|\bhead:\s*true")  # Supabase
LIMITED = re.compile(r"limit|skip|paginat|page|take|cursor|first\(|slice", re.IGNORECASE)
LONG_FUNCTION = 80  # lines
MOST = 5  # findings of one kind

# Each question names one request or page of the project. A point is what a good answer covers, and a hint that doesn't give it away.
READING = (
    ("Your {place} reads `{model}`. Suppose one million people used your project. What breaks first here, and what would you change?",
     ("Measure first, to find out what is slow.", "How do you know where the time goes?"),
     ("An index on the fields that are searched or sorted.", "How does the database find the right rows quickly?"),
     ("Return one page of results, not everything.", "How much data does one reply hold?"),
     ("Keep frequent results in a cache.", "Do you have to ask the database every time?"),
     ("Run several copies of the server behind a load balancer.", "What if one server is not enough?")),
    ("A user says that {the_place} has been slow since yesterday. How do you find the cause?",
     ("Look at logs or measurements to see when it began and whom it affects.", "Where do you look first?"),
     ("Check what changed yesterday, such as a new version or much more data.", "What could have changed?"),
     ("Look at how the database runs the query, for example with `EXPLAIN`.", "How do you check the query itself?"),
     ("Confirm the cause with a measurement before and after the fix.", "How do you know that it is fixed?")),
)
WRITING = (
    ("Two people send `{route}` at the same moment, and both change `{model}`. What can go wrong, and how do you prevent it?",
     ("Both can read the same old value, and one change gets lost.", "What if both read before one of them writes?"),
     ("A transaction with a lock, or a single atomic update, prevents it.", "How do you make reading and writing one step?"),
     ("A unique rule in the database stops duplicates even if the code misses them.", "What is the last protection in the database?")),
    ("The database can't be reached while someone sends `{route}`. What happens now, and what should happen?",
     ("The user gets a clear message, without technical details.", "What does the user see?"),
     ("A time limit, so that waiting requests don't pile up.", "How long should the server wait?"),
     ("Trying again is only safe if doing it twice causes no harm.", "Is it safe to send it again?"),
     ("Someone is told, through a log or an alarm.", "How do you find out about it?")),
    ("How would you test `{route}`? Name the cases you would check.",
     ("The normal case, including what is in the database afterwards.", "What do you check after a success?"),
     ("Missing or wrong input.", "What if a field is missing?"),
     ("A user who is not logged in, or who has no right to do it.", "Who should not be able to do it?"),
     ("A test database that is empty or fresh for each test.", "What data does the test start with?")),
)
PAGE = (
    ("How would you make the page `{page}` appear faster? Name what you would look at first, and why.",
     ("Measure first: what takes the time, the code, the data or the pictures?", "How do you find out what is slow?"),
     ("Load `{model}` on the server, or before the visitor needs it, and not only after the page has appeared.", "When does the page start to load its data?"),
     ("Smaller pictures, loaded only when they come into view.", "What is usually the largest part of a page?"),
     ("Send less code to the browser.", "What does the browser have to download before it shows anything?")),
    ("While the page `{page}` loads `{model}`, the connection breaks. What does the visitor see, and what should they see?",
     ("A sign that something is loading, until it is there.", "What is on the screen during the loading?"),
     ("A clear message with a way to try again.", "What can the visitor do then?"),
     ("An error must look different from an empty list.", "How does the visitor know that there is nothing, or that something failed?"),
     ("The error is recorded, so that you hear about it.", "How do you find out about it?")),
)
DIRECT = (
    "Your page `{page}` reads `{model}` directly from the database, without a server of yours in between. What do you gain and lose, and when would you change it?",
    ("Fewer parts to write and to run.", "What do you not have to build?"),
    ("Only the rules in the database protect the data.", "What stops a visitor from asking for something else?"),
    ("Nobody can check, limit or keep results between the browser and the database.", "Where could you limit how often someone asks?"),
    ("A server of your own is needed once there are secrets, complex rules or heavy use.", "What would make you change it?"),
)
MEMORY = (
    "`{name}` in {file} keeps its data in the memory of the server. What happens to it after a restart, and what if two copies of the server run?",
    ("After a restart, everything in it is gone.", "What is left after a restart?"),
    ("Each copy has its own data, so they don't agree.", "What does the second copy know?"),
    ("A shared store such as Redis or the database solves both.", "Where could the data be instead?"),
    ("It grows until old entries are removed.", "What if it never stops growing?"),
)
OTHERS = {"nodemailer": "the mail server", "resend": "the mail service", "@sendgrid/mail": "the mail service", "smtplib": "the mail server", "flask_mail": "the mail server",
          "stripe": "the payment service", "razorpay": "the payment service", "openai": "the AI service", "cloudinary": "the file service"}
OTHER = (
    "Your `{route}` depends on {service}. What happens when it is slow or down, and what should happen?",
    ("The user gets a clear answer, and not an endless wait.", "What does the user see?"),
    ("A time limit for the call.", "How long does your code wait?"),
    ("The work is stored and tried again later.", "Is it lost, or can it be done later?"),
    ("Trying again must not do it twice.", "What if it had worked after all?"),
)
SIGNING_IN = (
    "Somebody tries thousands of passwords on `{route}`. What happens today, and how would you stop it?",
    ("Limit the tries for each account and each address.", "How often may someone try?"),
    ("Store passwords with a slow function such as bcrypt or Argon2.", "How are the passwords stored?"),
    ("Give the same reply for a wrong name and a wrong password.", "Does the reply reveal which names exist?"),
    ("Offer a second factor.", "What if the password is already known?"),
)
RELEASE = (
    "How would you bring a new version of this project to its users without an interruption?",
    ("Tests run by themselves before every release.", "What has to happen before a release?"),
    ("The new version starts next to the old one and gets users only when it is healthy.", "When does the new version get its first users?"),
    ("There is a quick way back.", "What if the new version is broken?"),
    ("Changes of the database have to fit both versions for a while.", "What about changes of the tables?"),
)
PITCH = (
    "Tell me about this project in two minutes, as if I had never heard of it.",
    ("Which problem it solves, and for whom.", "Who uses it, and what for?"),
    ("What you built yourself.", "What was your own part?"),
    ("How it is built, from the screen to the database.", "Which parts does it have, and how do they work together?"),
    ("The hardest problem, and how you solved it.", "What was difficult?"),
    ("One decision, with its reason and its drawback.", "Which decision would you defend?"),
    ("What you would improve next.", "What is not good yet?"),
)


@dataclass
class Finding:
    """Something an interviewer is likely to ask about. It is not always a mistake."""

    kind: str  # open, unlimited, unanswered, secret, long, untested
    text: str
    ask: str
    evidence: list[Evidence]


class Study:
    def __init__(self, builder: OpenBuilder):
        self.open, self.base, self.space, self.project = builder, builder.base, builder.space, builder.space.project

    # --- technologies ---------------------------------------------------

    def technologies(self) -> list[dict]:
        found = []
        for purpose, names in self.open.technologies().items():
            for name, places in names.items():
                lesson = {k: v for k, v in LESSONS[name].items() if k != "ask"}
                found.append({"name": name, "purpose": purpose, "files": len({p.path for p in places}), "evidence": places[:8], **lesson})
        return sorted(found, key=lambda t: -t["files"])

    def questions(self) -> list[OpenQuestion]:
        return [*self.lessons(), *self.designs(), self.points("pitch", 1, PITCH, ["Introduction"])]

    def lessons(self) -> Iterator[OpenQuestion]:
        for purpose, names in self.open.technologies().items():
            for name in names:
                for ask in LESSONS[name]["ask"]:
                    yield self.points("technology", 2, ask, [f"{purpose}: {name}"])

    def points(self, kind: str, level: int, text: tuple | list, about: list[str]) -> OpenQuestion:
        prompt, *points = text
        facts = [Fact(point, [], "point", hint=hint) for point, hint in points]
        return self.open.question(kind, level, prompt, "", facts, [], about)

    # --- system design --------------------------------------------------

    def designs(self) -> Iterator[OpenQuestion]:
        reading = self.example({"GET"}, {"read"})
        writing = self.example({"POST", "PUT", "PATCH"}, {"write"})
        for scenarios, found in ((READING, reading), (WRITING, writing)):
            for prompt, *points in scenarios if found else ():
                route, model = found
                shown = f"{route.method} {route.pattern}"
                yield self.points("design", 3, (prompt.format(route=shown, place=f"`{shown}`", the_place=f"`{shown}`", model=model), *points),
                                  [route.id, route.handler])
        yield from self.page_designs(bool(reading))
        yield from self.server_designs()
        login = next((r for r in self.base.certain() if r.method == "POST" and LOGIN.search(r.pattern)), None)
        if login:
            prompt, *points = SIGNING_IN
            yield self.points("design", 3, (prompt.format(route=f"POST {login.pattern}"), *points), [login.id])
        yield self.points("design", 3, RELEASE, ["Release"])

    def page_designs(self, enough: bool) -> Iterator[OpenQuestion]:
        """About pages that read the database themselves, or get their data with a request."""
        screens = self.base.screens
        direct = [(screen, op.target) for screen in screens.known for op, _ in screens.data(screen) if op.action == "read"]
        used = Counter(target for _, target in direct)
        # Not twice the same page: the first question gets the page with the most data, the next one another.
        direct.sort(key=lambda f: (bool(PEOPLE.search(f[1])), -len(screens.data(f[0])), used[f[1]], f[0].address))
        pages = list({screen.id: (screen, model) for screen, model in reversed(direct)}.values())[::-1]
        if not pages:
            return
        in_browser = [f for f in pages if any(op.api == "Supabase" for op, _ in screens.data(f[0])) and self.in_browser(f[0])]
        texts = [DIRECT] if in_browser else []
        texts += [*PAGE, *(() if enough else READING)]
        for number, (prompt, *points) in enumerate(texts):
            screen, model = (in_browser or pages)[0] if prompt == DIRECT[0] else pages[number % len(pages)]
            names = {"page": screen.address, "place": f"page `{screen.address}`", "the_place": f"the page `{screen.address}`", "model": model}
            yield self.points("design", 3, (prompt.format(**names), *((p.format(**names) if "{" in p else p, h) for p, h in points)), [screen.id, screen.component])

    def in_browser(self, screen) -> bool:
        """Next.js runs a page on the server, unless a file says `use client`. Other pages always run in the browser."""
        if not re.search(r"(?:^|/)app/(?:.*/)?page\.[jt]sx?$", screen.path):
            return True
        return re.match(r"\s*[\"']use client[\"']", "\n".join(self.space.lines(screen.path))) is not None

    def server_designs(self) -> Iterator[OpenQuestion]:
        """What a server keeps in its memory, and which services it needs."""
        packages = Parts(self.base).packages()
        remembered: set[str] = set()
        asked: set[str] = set()
        for route in self.base.certain():
            if not route.handler:
                continue
            reached = [s for s in self.base.reach.must(route.handler) if self.base.symbols[s].kind != "module"]
            for symbol in reached:
                path = self.base.symbols[symbol].path
                facts, text = self.space.files[path], self.base.reach.text(symbol)
                for (scope, name), value in facts.inits.items():
                    if scope == facts.module_id and value.kind == "creates" and value.name in ("Map", "Set") and name not in remembered \
                            and re.search(rf"\b{re.escape(name)}\.(?:set|add)\(", text):
                        remembered.add(name)
                        prompt, *points = MEMORY
                        yield self.points("design", 3, (prompt.format(name=name, file=self.base.short(path)), *points), [route.id, symbol])
                for package, service in OTHERS.items():
                    names = {alias for alias, used in facts.imports.items() if used.module.split("/")[0] == package or used.module == package}
                    if service not in asked and path in packages.get(package, {}) and any(re.search(rf"\b{re.escape(n)}\b", text) for n in names):
                        asked.add(service)
                        prompt, *points = OTHER
                        yield self.points("design", 3, (prompt.format(route=f"{route.method} {route.pattern}", service=service), *points), [route.id, route.handler])

    def example(self, methods: set[str], actions: set[str]) -> tuple[Route, str] | None:
        """The request that says most about the project. Every project has users, so another model is better."""
        used = Counter(op.target for op in self.project.db_ops)
        sent = {call.route for call in self.base.calls}
        found = [(route, op.target) for route in self.base.certain() if route.handler and route.method in methods and not LOGIN.search(route.pattern)
                 for op, _ in self.open.operations(route.handler) if op.action in actions]
        return max(found, key=lambda f: (not PEOPLE.search(f[1]), f[0].id in sent, used[f[1]], -len(f[0].pattern)), default=None)

    # --- points to check ------------------------------------------------

    def findings(self) -> list[Finding]:
        kinds = (self.without_check, self.without_limit, self.without_answer, self.secrets, self.long_functions, self.untested)
        return [finding for kind in kinds for finding in list(kind())[:MOST]]

    def without_check(self) -> Iterator[Finding]:
        for route in self.base.certain():
            if route.method == "GET" or not route.handler or self.base.might_run_before(route) != set():
                continue
            if FOR_ALL.search(route.pattern) or FOR_ALL.search(self.base.symbols[route.handler].name):
                continue
            change = next(((op, chain) for op, chain in self.open.operations(route.handler) if op.action in WRITES), None)
            if change:
                op, chain = change
                yield Finding("open", f"`{route.method} {route.pattern}` can change `{op.target}`, and no check runs before the handler.",
                              "Who may do this? If the handler checks it itself, know the line. If everybody may, know why.",
                              [self.base.at(route.path, route.line), *map(self.base.step, chain), self.base.at(op.path, op.line)])

    def without_limit(self) -> Iterator[Finding]:
        for op in self.project.db_ops:
            symbol = self.base.symbols[op.caller]
            if op.action != "read" or not op.target or is_test(op.path) or symbol.kind not in FUNCTIONS:
                continue
            lines = self.space.lines(op.path)
            if op.api == "Supabase":
                text = "\n".join(lines[op.line - 1 : op.line + 20])
                chain = balanced(text, max(0, text.find("from(")))
                if ".select(" in chain and not ONLY_SOME.search(chain):
                    yield Finding("unlimited", f"`{symbol.name}` seems to read all of `{op.target}` at once.",
                                  "What happens when there are a million of them?", [self.base.at(op.path, op.line)])
                continue
            thing = f"that `{op.target}` can find" if op.api == "MyBatis" else f"of `{op.target}`"  # there, the target is a class with queries
            if READS_ALL.search(lines[op.line - 1]) and not LIMITED.search("\n".join(lines[symbol.line - 1 : symbol.end_line])):
                yield Finding("unlimited", f"`{symbol.name}` seems to read all {thing} at once.",
                              "What happens when there are a million of them?", [self.base.at(op.path, op.line)])

    def without_answer(self) -> Iterator[Finding]:
        if not self.base.routes:
            return
        for call in self.base.calls:
            path = call.url.split("?")[0]
            # Only an address that is written out. With an unknown beginning, it can belong to any server.
            line = self.space.lines(call.path)[call.line - 1]
            written = any(quote + path.split("{")[0] in line for quote in "\"'`") and re.match(r"/[^/.]+[^.]*$", path)
            if written and call.note == NO_ROUTE and not self.base.goes_elsewhere(call):
                yield Finding("unanswered", f"`{call.method} {call.url}` is sent, but no route of this project was found for it.",
                              "Is it left over, answered by another service, or a mistake?", [self.base.at(call.path, call.line)])

    def secrets(self) -> Iterator[Finding]:
        for path in self.space.files:
            if is_test(path):
                continue
            before = self.space.lines(path)
            after = redact("\n".join(before))[0].split("\n")
            for number, (old, new) in enumerate(zip(before, after, strict=False), 1):
                if old != new and "@" not in old:  # an e-mail address is no secret
                    yield Finding("secret", "This line seems to hold a password or key.",
                                  "Where do secrets belong instead? What do you do with one that was published?", [Evidence(path, number, new.strip()[:200])])
                    break  # one for each file is enough

    def long_functions(self) -> Iterator[Finding]:
        found = [s for s in self.base.symbols.values() if s.kind in FUNCTIONS and self.base.own(s.id) and s.end_line - s.line >= LONG_FUNCTION and not is_test(s.path)]
        for symbol in sorted(found, key=lambda s: s.line - s.end_line)[:3]:
            yield Finding("long", f"`{symbol.name}` has {symbol.end_line - symbol.line + 1} lines.",
                          "What does each part do, and how would you split it?", [self.base.of(symbol.id)])

    def untested(self) -> Iterator[Finding]:
        if not any(f["test"] for f in self.project.files):
            yield Finding("untested", "No tests were found.", "How do you know that it works? What would you test first?", [])
