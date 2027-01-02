"""What the course may say about a project. Everything here comes from the stored map, or from the words of the author."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cached_property

from ..guide import _area, _count, _list

MOST_LINES = 26  # of a function that is explained line by line
# Topics of the page about decisions where only the author knows the answer.
OWN = {
    "problem": ("The problem it solves", "Who had which difficulty before your project existed? One or two sentences."),
    "users": ("The people who use it", "Name a kind of person, such as “students who share a flat”, not “everybody”."),
    "part": ("My own part", "What did you build yourself, and what came from others, a course or a template?"),
    "hardest": ("The hardest problem", "What went wrong or was difficult, how did you find the reason, and what did you change?"),
    "next": ("What I would improve", "One thing that you would really do next, and why this one first."),
    "goal": ("The goal", "What did you want to reach? Best is something that can be checked, such as “ordering takes less than a minute”."),
    "learned": ("What I learned", "One thing that you understood wrongly before, and know better now."),
    "introduction": ("Introduction", "Two or three sentences about your project, as you would say them. There is a page for it, with help."),
}
VERBS = {"GET": "load", "POST": "add", "PUT": "change", "PATCH": "change", "DELETE": "delete"}


@dataclass
class Material:
    """`file(path)` gives {"text", "steps", "symbols"} of one file, or None."""

    name: str
    overview: dict
    questions: list[dict] = field(default_factory=list)  # the open questions of the kinds request and page: {"prompt", "about", "facts"}
    file: Callable[[str], dict | None] = lambda path: None
    decisions: dict[str, dict] = field(default_factory=dict)


@dataclass
class Area:
    """One feature: requests, or pages, whose addresses begin alike."""

    name: str
    routes: list[dict] = field(default_factory=list)
    screens: list[dict] = field(default_factory=list)


ACCOUNTS = ("user", "users", "auth", "account", "accounts", "session", "sessions", "login")
SAME = ("news", "status", "address", "analysis", "series", "analytics", "settings", "access", "canvas", "process", "business", "chaos", "sales")
SAID = re.compile(r"status [45]\d\d|Stops with an error")
ENDS = re.compile(r"^(?:return|throw|raise)\b[^;]{0,80}\b(?:\w*(?:Error|Exception)\b|abort\(|notFound\(|(?:unauthorized|forbidden|badRequest)\()")
ABSENT, NAMED = re.compile(r"`(?:!|not )([\w$.?]+)`"), re.compile(r"`[\w$.?]+`")
ASKED = re.compile(r"(?:Only|Otherwise,) if (.+):$")
VARIABLE = re.compile(r"[:{<*\[(]")
KNOWN = (
    (("login", "signin", "sign-in"), "log in"), (("logout", "signout", "sign-out"), "log out"), (("register", "signup", "sign-up"), "sign up"),
    (("upload", "uploads"), "upload a file"), (("search",), "search for something"), (("health", "healthz", "ping"), "ask whether the server is alive"),
)


def singular(word: str, article: bool = False) -> str:
    """`categories` → category. A word that isn't a plural stays, and gets no article."""
    one = word
    if word.lower() not in SAME and re.search(r"[^sui]s$", word, re.IGNORECASE):
        one = word[:-3] + "y" if word.endswith("ies") else word[:-2] if re.search(r"(?:ss|x|ch|sh)es$", word) else word[:-1]
    if not article or one == word:
        return one
    return f"{'an' if re.match(r'[aeio]|u(?!s|ni)', one, re.IGNORECASE) else 'a'} {one}"


def file_name(path: str) -> str:
    """`route.ts` alone says nothing, so the folder comes with it."""
    parts = path.split("/")
    generic = re.match(r"(?:route|page|index|layout|main|views|models|__init__)\.", parts[-1])
    return "/".join(parts[-2:]) if generic else parts[-1]


def block(kind: str, title: str = "", basis: str = "general", **more) -> dict:
    """One piece of a lesson. `basis` says how sure it is, see the start of this folder."""
    return {"kind": kind, "title": title, "basis": basis, **more}


def symbol(name: str) -> str:
    """`server/auth.js::protect` → `protect`"""
    return name.split("::")[-1]


def place(path: str, line: int, text: str = "") -> dict:
    return {"path": path, "line": line, "text": text}


MOVABLE = ("operation", "helper")  # kinds of facts that say what a function does. The others stand where they belong already


def in_order(facts: list, place: Callable[[object], tuple[str, int] | None]) -> list:
    """What a function does with the data, in the order of its lines. Whoever reads the facts takes their order for the order of events.
    `place` gives the file and line of a fact that may be moved. The others stay where they are."""
    found, files = list(facts), {}
    for number, fact in enumerate(facts):
        if at := place(fact):
            files.setdefault(at[0], []).append(number)
    for numbers in files.values():
        for number, fact in zip(numbers, sorted((facts[n] for n in numbers), key=lambda f: place(f)[1]), strict=True):
            found[number] = fact
    return found


class Facts:
    def __init__(self, material: Material):
        self.material, self.overview, self.name = material, material.overview, material.name
        self.guide = self.overview.get("guide") or {}
        self.learned = {idea["id"]: idea for idea in (self.overview.get("learn") or {}).get("ideas", [])}
        self.design = (self.overview.get("learn") or {}).get("design") or {}
        self.summary = self.overview.get("summary") or {}
        self.technologies = self.overview.get("technologies") or []
        self.answered = len(self.overview.get("routes") or [])
        self.routes = [r for r in self.overview.get("routes") or [] if "*" not in r["pattern"]]
        self.models = self.overview.get("models") or []
        self.findings = self.overview.get("findings") or []
        self.screens = self.guide.get("screens") or []
        self.settings = self.guide.get("settings") or []
        self.about = self.guide.get("about")
        self.story = {part["id"]: part for part in self.guide.get("story") or []}
        self.documents = self.overview.get("documents") or []
        self._files: dict[str, dict | None] = {}

    # --- the words of the author ----------------------------------------

    def decided(self, topic: str) -> dict:
        found = self.material.decisions.get(topic) or {}
        return {name: found.get(name) or "" for name in ("reason", "option", "drawback")}

    def own(self, name: str) -> str:
        return self.decided(OWN[name][0])["reason"]

    def written(self, *kinds: str) -> list[tuple[dict, dict]]:
        """(document, section) of these kinds, from the README, slides and other texts."""
        return [(document, section) for kind in kinds for document in self.documents for section in document["sections"] if section["kind"] == kind and section["text"]]

    # --- names ----------------------------------------------------------

    def file(self, path: str) -> dict | None:
        if path not in self._files:
            self._files[path] = self.material.file(path)
        return self._files[path]

    def found(self, idea: str) -> bool:
        return self.learned.get(idea, {}).get("state") == "found"

    def used_for(self, *words: str) -> list[dict]:
        return [t for t in self.technologies if any(word in t["purpose"] for word in words)]

    @cached_property
    def server(self) -> str:
        return next((t["name"] for t in self.used_for("the server")), next((t["name"] for t in self.used_for("the website") if self.routes), ""))

    @cached_property
    def screen(self) -> str:
        return next((t["name"] for t in self.used_for("the website", "the user interface")), "")

    @cached_property
    def database(self) -> str:
        """The database itself, not only the library that talks to it."""
        names = [t["name"] for t in self.used_for("the database")]
        return next((n for n in names if n not in LIBRARIES), names[0] if names else "")

    @cached_property
    def things(self) -> list[str]:
        return [m["name"] for m in self.models]

    @cached_property
    def languages(self) -> list[str]:
        named = {"javascript": "JavaScript", "typescript": "TypeScript", "tsx": "TypeScript", "python": "Python", "java": "Java"}
        return list(dict.fromkeys(named.get(name, name) for name in self.summary.get("languages") or {}))

    @property
    def web(self) -> bool:
        return bool(self.routes or self.screens or self.server or self.screen or self.summary.get("requests"))

    @property
    def data(self) -> bool:
        return bool(self.models or self.database)

    @cached_property
    def direct(self) -> bool:
        """The browser asks the database itself, as with Supabase."""
        return self.found("row-rules")

    # --- features -------------------------------------------------------

    @cached_property
    def questions(self) -> dict[str, dict]:
        """The proven facts of each request and page, by its id."""
        return {q["about"][0]: q for q in self.material.questions if q["about"]}

    def facts_of(self, item: dict) -> list[dict]:
        key = item["id"] if "pattern" in item else f"page: {item['address']}"
        found = (self.questions.get(key) or {}).get("facts") or []
        return in_order(found, lambda f: (f["evidence"][0]["path"], f["evidence"][0]["line"]) if f.get("kind") in MOVABLE and f["evidence"] else None)

    @cached_property
    def areas(self) -> list[Area]:
        """The features, the largest first. Small ones are put together, so that nobody has to open ten tiny lessons."""
        found: dict[str, Area] = {}
        for route in self.routes:
            name = _area(route["pattern"])
            found.setdefault(name, Area(name)).routes.append(route)
        ids = {r["id"]: area for area in found.values() for r in area.routes}
        if found:
            for screen in self.screens:
                sent = Counter(ids[s].name for s in screen["sends"] if s in ids)
                name = _area(screen["address"])
                area = found.get(name) or found.get(name + "s") or (found[sent.most_common(1)[0][0]] if sent else None)
                if area:
                    area.screens.append(screen)
        if len(found) < 2 or not any(a.screens for a in found.values()):  # the pages tell more than a handful of requests
            known = {s["address"] for area in found.values() for s in area.screens}
            for screen in self.screens:
                if screen["address"] not in known:
                    name = _area(screen["address"])
                    found.setdefault(name, Area(name)).screens.append(screen)
        areas = sorted(found.values(), key=lambda a: -(2 * len(a.routes) + len(a.screens)))
        big = [a for a in areas if a.name and len(a.routes) + len(a.screens) > 2][:7] or [a for a in areas if a.name][:4]
        rest = [a for a in areas if a not in big]
        if len(rest) == 1 and rest[0].name:
            return big + rest
        return big + ([Area("", [r for a in rest for r in a.routes], [s for a in rest for s in a.screens])] if rest else [])

    def title(self, route: dict) -> str:
        return f"{route['method']} {route['pattern']}"

    def purpose(self, route: dict) -> str:
        """What a request is for, from its method and address: `PUT /api/orders/:id/pay` → change an order (pay)"""
        area, verb = _area(route["pattern"]), VERBS.get(route["method"], "use")
        parts = [p for p in route["pattern"].split("/") if p]
        one = any(VARIABLE.match(p) for p in parts)
        last = parts[-1] if parts else ""
        special = last if last not in (area, "api") and not VARIABLE.match(last) else ""
        known = next((text for words, text in KNOWN if last.lower() in words), "")
        if known:
            return known
        if not area:
            return "open the start of the server"
        if last.lower() in ("me", "profile", "account", "myprofile"):
            return f"{verb if verb != 'add' else 'save'} their own profile"
        if re.fullmatch(r"my[-_]?\w{3,}", last, re.IGNORECASE):
            return f"{verb} their own {re.sub(r'^my[-_]?', '', last, flags=re.IGNORECASE)}"
        if route["method"] == "POST" and one and singular(special) != special:
            return f"add {singular(special, True)} to {singular(area, True)}"
        if route["method"] == "POST":
            thing = f"send something to “{area}”" if special or one or singular(area) == area else f"add {singular(area, True)}"
        else:
            thing = f"{verb} " + (f"“{area}”" if singular(area) == area else singular(area, True) if one or verb == "delete" else area)
        return thing + (f" ({special})" if special else "")

    def pages_of(self, route: dict) -> list[str]:
        """The addresses of the pages that can send this request."""
        shown = {id for sender in route["senders"] for id in sender.get("screens") or []}
        return [s["address"] for s in self.screens if s["component"] in shown or route["id"] in s["sends"]]

    def told(self, route: dict) -> list[str]:
        """The way of a request in sentences that somebody can say out loud. Each one is proven, except that answers go back at the end."""
        pages = self.pages_of(route)
        found = [f"When somebody wants to {self.purpose(route)}, the browser sends `{self.title(route)}` to the server." if route["senders"]
                 else f"The request `{self.title(route)}` is there to {self.purpose(route)}."]
        if pages:
            found.append(f"That can happen on the page {_list([f'`{p}`' for p in pages], 3)}." if len(pages) == 1 else f"That can happen on {_count(len(pages), 'page')}, such as `{pages[0]}`.")
        if route["guards"]:
            names = [f"`{symbol(g)}`" for g in route["guards"]]
            found.append(f"Before anything else, {_list(names, 4)} run{'s' if len(names) == 1 else ''}. A function in this place can stop the request, for example when somebody isn't logged in.")
        if route.get("handler"):
            found.append(f"Then {self.handler(route)} does the work.")
            called = [symbol(s["id"]) for s in route["steps"] if s["depth"] == 1 and s["id"] not in route["guards"] and symbol(s["id"]) not in self.things]
            helpers = [name for name in dict.fromkeys(called) if name[:1].islower() and "." not in name] or list(dict.fromkeys(called))
            if helpers:
                found.append(f"It gets help from {_list([f'`{name}`' for name in helpers], 4)}.")
        reads, changes = self.reads(route), self.changes(route)
        if reads or changes:
            does = [f"reads {_list([f'`{t}`' for t in reads], 3)}"] if reads else []
            does += [f"changes {_list([f'`{t}`' for t in changes], 3)}"] if changes else []
            found.append(f"It {' and '.join(does)} in the database.")
        return [*found, "At the end, the server sends an answer back, and the browser can show it."]

    def worker(self, route: dict) -> str:
        """The name of the function that answers. Empty if it has none, as with `app.get("/", (req, res) => …)`."""
        name = symbol(route.get("handler") or "")
        return name if re.fullmatch(r"[\w$.]+", name) else ""

    def handler(self, route: dict) -> str:
        if not route.get("handler"):
            return ""
        file = file_name(route["handler"].split("::")[0])
        return f"`{self.worker(route)}` in {file}" if self.worker(route) else f"a function without a name in {file}"

    def changes(self, route: dict) -> list[str]:
        return list(dict.fromkeys(d["target"] for d in route["data"] if d["action"] in ("write", "delete") and d["target"]))

    def reads(self, route: dict) -> list[str]:
        return list(dict.fromkeys(d["target"] for d in route["data"] if d["action"] in ("read", "query") and d["target"]))

    @cached_property
    def guards(self) -> Counter:
        return Counter(symbol(g) for r in self.routes for g in r["guards"])

    @cached_property
    def changing(self) -> list[dict]:
        return [r for r in self.routes if r["method"] != "GET"]

    @cached_property
    def busiest(self) -> dict | None:
        """The request that shows most of the project: the browser sends it, it is checked, and it changes something. Something new that is
        about the project itself is easier to understand than a changed password."""
        def worth(route: dict) -> tuple:
            stations = bool(route["senders"]) + bool(route["guards"]) + bool(self.changes(route)) + bool(route["steps"] or self.reads(route)) + bool(self.worker(route))
            return stations + (route["method"] == "POST") - (_area(route["pattern"]).lower() in ACCOUNTS), len(route["steps"]) + len(route["data"])
        return max(self.routes, key=worth, default=None)

    # --- code in plain words --------------------------------------------

    def explained(self, name: str, most: int = MOST_LINES) -> dict | None:
        """A function with a sentence for its lines. `name`: `path::function`"""
        path = name.split("::")[0]
        file = self.file(path)
        found = next((s for s in (file or {}).get("symbols", []) if s["id"] == name), None)
        return self.lines(path, found["line"], found["end"], most) if found else None

    def excerpt(self, path: str, most: int = 28) -> dict | None:
        """The beginning of a file without its imports, word for word."""
        text = ((self.file(path) or {}).get("text") or "").split("\n")
        start = next((n for n, line in enumerate(text) if line.strip() and not re.match(r"\s*(?:import\b|from\b|package\b|const .*require\(|[\"']use |//|#|/?\*|\})", line)), None)
        if start is None:
            return None
        return {"code": "\n".join(line[:200] for line in text[start:start + most]).rstrip(), "path": path, "line": start + 1, "more": max(0, len(text) - start - most)}

    def around(self, path: str, line: int, idea: str) -> dict | None:
        """The function around a line, or a few lines, if some of it can be explained. The lines about the idea come first."""
        file = self.file(path)
        if not file:
            return None
        inside = [s for s in file["symbols"] if s["line"] <= line <= s["end"] and s["end"] - s["line"] < 60]
        start, end = max(((s["line"], s["end"]) for s in inside), key=lambda s: s[0] - s[1], default=(line - 2, line + 8))
        steps = [s for s in file["steps"] if start <= s["line"] <= end]
        if len(steps) > 9:  # a window with the wanted line in it
            at = next((n for n, s in enumerate(steps) if idea in s["ideas"] and s["line"] >= line), next((n for n, s in enumerate(steps) if s["line"] >= line), 0))
            first = max(0, min(at - 3, len(steps) - 9))
            start, end = steps[first]["line"], steps[first + 8]["line"]
        return self.lines(path, start, end, 9)

    def lines(self, path: str, start: int, end: int, most: int) -> dict | None:
        file = self.file(path)
        text = file["text"].split("\n")
        found = [{"line": s["line"], "code": text[s["line"] - 1].strip()[:240], "text": s["text"]} for s in file["steps"] if start <= s["line"] <= end and s["line"] <= len(text)]
        return {"path": path, "lines": found[:most], "more": max(0, len(found) - most)} if len(found) > 1 else None

    def refusals(self, route: dict) -> list[dict]:
        """Where the handler answers with an error, and when. That is what happens when something fails."""
        found = self.explained(route["handler"], 200) if route.get("handler") else None
        every = (found or {}).get("lines", [])
        lines = []
        for number, line in enumerate(every):
            if SAID.search(line["text"]) or ENDS.search(line["code"]):
                said = re.search(r"""["'`]([^"'`]{3,60})["'`]""", line["code"])
                text = line["text"] if SAID.search(line["text"]) else f"Ends here with an error{f': “{said[1]}”' if said else ''}."
                when = "" if text.startswith("Only ") else self.when(found["path"], every, number)
                lines.append({**line, "text": f"{when}, it {text[0].lower()}{text[1:]}" if when else text, "when": when})
        refused = []
        for line in lines:  # `res.status(404)` and `throw new Error("Not found")` belong together
            if refused and line["line"] - refused[-1]["line"] <= 2 and "Stops with" not in refused[-1]["says"]:
                refused[-1]["says"] = f"{refused[-1]['says'].rstrip('.')}. {line['text']}"  # the second one has no condition of its own
            else:
                refused.append(place(found["path"], line["line"], line["code"]) | {"says": line["text"], "when": line["when"]})
        return refused[:6]

    def when(self, path: str, lines: list[dict], number: int) -> str:
        """The condition right above a line: "If `!user`". After an else, it is the one that its `if` asked for."""
        if not number or lines[number]["line"] - lines[number - 1]["line"] > 4:
            return ""
        above = lines[number - 1]
        if asked := ASKED.match(above["text"]):
            absent = ABSENT.fullmatch(asked[1])
            return f"If `{absent[1]}` is missing or false" if absent else f"If {asked[1]}"
        if above["text"].startswith("Runs only if something above failed"):
            return "If something above failed"
        if above["text"] == "Otherwise:":
            text = self.file(path)["text"].split("\n")
            deep = [len(text[x["line"] - 1]) - len(text[x["line"] - 1].lstrip()) for x in lines[:number]]
            first = next((n for n in range(number - 2, -1, -1) if deep[n] == deep[-1] and ASKED.match(lines[n]["text"])), None)
            if first is None or not lines[first]["text"].startswith("Only if"):
                return ""
            condition = ASKED.match(lines[first]["text"])[1]
            return f"If {condition} is missing or false" if NAMED.fullmatch(condition) else f"If {condition} isn't true"
        return ""


LIBRARIES = {"SQLAlchemy", "Prisma", "Sequelize", "Spring Data", "Drizzle", "TypeORM", "MyBatis"}

__all__ = ["OWN", "Area", "Facts", "Material", "_area", "_count", "_list", "block", "file_name", "place", "symbol"]
