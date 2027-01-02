"""The lessons that no book has: what this one project is, what it can do, what it keeps, and where it can fail.

Each sentence is filled with what the map proves. What only the author can know is asked, never invented.
"""

from __future__ import annotations

import random
import re
from collections.abc import Callable, Iterator

from .facts import OWN, Area, Facts, _area, _count, _list, block, file_name, place, symbol
from .texts import Check, folder, sections

SAYING = {name: parts for name, _, parts in sections(folder("project.md"))}  # the texts around the facts
MOST_ROWS = 14


def paragraphs(name: str, part: str) -> list[str]:
    return [" ".join(p.split()) for p in SAYING[name][part].split("\n\n") if p.strip()]


def entries(name: str, part: str) -> list[str]:
    return [line.strip() for line in SAYING[name][part].splitlines() if line.strip()]


def choose(facts: Facts, prompt: str, right: str, others: list[str], why: str, wrong: str, level: int = 1) -> Check | None:
    """A question about the project itself. `others` must be wrong for sure."""
    others = [o for o in dict.fromkeys(others) if o != right]
    random.Random(prompt).shuffle(others)
    if len(others) < 2:
        return None
    return Check(prompt, [right, *others[:3]], [why, *[wrong] * len(others[:3])], 0, level)


def capital(text: str) -> str:
    return text[:1].upper() + text[1:]


def names(items: list[str], most: int = 4) -> str:
    return _list([f"`{x}`" for x in items], most)


class Pages:
    def __init__(self, facts: Facts):
        self.facts = facts

    def lessons(self) -> Iterator[dict]:
        facts = self.facts

        def lesson(id: str, title: str, gist: str, chapter: str, source: Callable[[], dict], minutes: int = 6, needs: tuple[str, ...] = ()) -> dict:
            return {"id": id, "title": title, "gist": gist, "chapter": chapter, "form": "project", "state": "found", "minutes": minutes, "needs": list(needs), "source": source}

        yield lesson("your-project", "What is your project?", "What it is, which problem it solves, who it is for, and how to say that in two sentences.", "project", self.what, 8)
        if facts.routes or facts.screens:
            yield lesson("your-tour", "A tour: everything people can do", "All pages and actions of your project, in plain words.", "project", self.tour, 6)
        if facts.busiest or facts.guide.get("example"):
            yield lesson("your-example", "What happens when somebody uses it?", "One action from the first click to the answer, told without difficult words.", "project", self.example, 7)
        if len(facts.technologies) > 1:
            yield lesson("your-tools", "How your technologies work together", "Who does which job, and who hands work to whom.", "technologies", self.together, 7)
        if facts.design.get("parts"):
            yield lesson("your-parts", "The big picture of your project", "The parts it is made of, what each one does, and what happens when one is gone.", "architecture", self.parts, 9, ("front-back",))
        if facts.busiest and facts.busiest.get("handler"):
            yield lesson("your-way", "The way of one request through your code", "The same action as before, now with every file and line.", "architecture", self.way, 9, ("http", "middleware"))
        for number, area in enumerate(facts.areas):
            title = f"Feature: {capital(area.name.replace('-', ' '))}" if area.name else "The smaller features"
            yield lesson(f"feature-{number}-{''.join(c for c in area.name.lower() if c.isalnum() or c == '-')[:40] or 'more'}", title, self.gist(area), "features", lambda area=area: self.feature(area), 9)
        if facts.models:
            yield lesson("your-data", "What your project keeps", f"The data of your project: {names(facts.things)}. Who reads it, and who changes it.", "data", self.data, 8, ("database",))
        if facts.guide.get("first") or facts.guide.get("parts"):
            yield lesson("your-files", "The files you should know", "Where to start reading, and what each folder is for.", "code", self.files, 7, ("reading",))
        if facts.technologies:
            yield lesson("your-decisions", "How to defend a decision", "“Why did you do it like this?” is the most common question of all.", "code", self.decisions, 7)
        if facts.routes or facts.design.get("parts"):
            yield lesson("your-failures", "What happens when something goes wrong?", "Where your project can fail, and what a visitor sees then.", "trouble", self.failures, 8, ("errors", "http"))
        yield lesson("your-challenge", "How to talk about a hard problem", "“What was the biggest challenge?” Find your own story, and tell it well.", "trouble", self.challenge, 8)
        yield lesson("your-limits", "What your project can't do yet", "Its limits, said honestly, and why honesty helps you here.", "future", self.limits, 7)
        yield lesson("your-next", "What you would do next", "Ideas that fit your project, and how to choose one of them.", "future", self.following, 7)

    # --- small helpers --------------------------------------------------

    def gist(self, area: Area) -> str:
        parts = [_count(len(area.routes), "request")] if area.routes else []
        parts += [_count(len(area.screens), "page")] if area.screens else []
        return capital(f"{' and '.join(parts)} around {f'“{area.name}”' if area.name else 'several small things'}, explained with your own code.")

    def quoted(self, title: str, *kinds: str, most: int = 6) -> dict | None:
        """What the author wrote about something, word for word."""
        found = [{"text": text, "path": document["path"], "line": section["line"], "form": document["form"], "heading": section["title"]}
                 for document, section in self.facts.written(*kinds) for text in section["text"][: most if len(kinds) == 1 else 4]][:most]
        return block("quotes", title, "words", quotes=found) if found else None

    def ask(self, name: str) -> dict:
        topic, hint = OWN[name]
        return block("ask", topic, "you", topic=topic, saved=self.facts.own(name), text=[hint])

    def requests(self, routes: list[dict], most: int = MOST_ROWS) -> dict:
        """A table of requests. Who may use them is only said if something runs before them."""
        guarded = any(r["guards"] for r in routes)
        rows = [[f"`{self.facts.title(r)}`", capital(self.facts.purpose(r)) + ".", *([names([symbol(g) for g in r["guards"]], 3) if r["guards"] else "Nothing was found"] if guarded else [])] for r in routes[:most]]
        return block("table", "The requests", "code", head=["Request", "What it is for", *(["What runs first"] if guarded else [])], rows=rows, more=max(0, len(routes) - most),
                     after="What it is for is read from the address and the method. Change it in your head if the name misleads.")

    def pages(self, screens: list[dict], most: int = MOST_ROWS) -> dict:
        titles = {r["id"]: self.facts.title(r) for r in self.facts.routes}
        rows = []
        for screen in screens[:most]:
            sent = [titles[s] for s in screen["sends"] if s in titles]
            does = ([f"sends {names(sent, 3)}"] if sent else []) + ([f"reads {names(screen['reads'], 3)}"] if screen["reads"] else []) + ([f"changes {names(screen['changes'], 3)}"] if screen["changes"] else [])
            rows.append([f"`{screen['address']}`", f"`{symbol(screen['component'])}`" if screen["component"] else "", capital(" and ".join(does)) + "." if does else "Shows something. No request was found."])
        return block("table", "The pages", "code", head=["Address", "Component", "What it does"], rows=rows, more=max(0, len(screens) - most))

    def shown(self, name: str, title: str, most: int = 26) -> dict | None:
        lines = self.facts.explained(name, most)
        return block("lines", title, "code", **lines) if lines else None

    # --- chapter 1 ------------------------------------------------------

    def what(self) -> dict:
        facts, about = self.facts, self.facts.about
        said = [block("quotes", "What you wrote about it", "words", quotes=[{"text": about["text"], "path": about["path"], "line": about["line"], "form": "text", "heading": ""}])] if about else []
        more = self.quoted("More of your own words", "about", most=4)
        if more:
            more["quotes"] = [q for q in more["quotes"] if not about or q["text"] != about["text"]]
        seen = []
        if facts.screens:
            seen.append({"text": f"Visitors can open {_count(len(facts.screens), 'page')}, such as {names([s['address'] for s in facts.screens], 4)}.", "evidence": [place(facts.screens[0]["path"], facts.screens[0]["line"])]})
        if facts.routes:
            seen.append({"text": f"A server answers {_count(facts.answered, 'request')}. They are about {_list([f'“{n}”' for n in dict.fromkeys(_area(r['pattern']) for r in facts.routes) if n] or ['the start'], 6)}.",
                         "evidence": [place(facts.routes[0]["path"], facts.routes[0]["line"])]})
        if facts.data:
            where = next((t["evidence"] for t in facts.technologies if t["name"] == facts.database), [])
            seen.append({"text": f"It keeps data{f' in {facts.database}' if facts.database else ''}" + (f": {names(facts.things, 6)}." if facts.things else "."), "evidence": where})
        if facts.summary.get("files"):
            seen.append({"text": f"It has {_count(facts.summary['files'], 'file')} with about {round(facts.summary.get('lines', 0), -2) or facts.summary.get('lines', 0):,} lines, written in {_list(facts.languages, 3)}.", "evidence": []})
        blocks = [
            block("text", "Why we begin here", text=paragraphs("what", "start")),
            *said, more if more and more["quotes"] else None,
            None if said or more else block("note", "Your project doesn't say what it is", "you", text=paragraphs("what", "silent")),
            block("facts", "What the code shows", "code", facts=seen),
            block("text", "The problem comes first", text=paragraphs("what", "problem")),
            self.quoted("What you wrote about the problem and the goal", "problem", "goal"),
            self.ask("problem"),
            block("text", "Who is it for?", text=paragraphs("what", "users")),
            self.quoted("What you wrote about the people", "users"),
            self.ask("users"),
            self.quoted("The features, in your own words", "features", most=12),
            block("example", "How it sounds", text=paragraphs("what", "example")),
            block("steps", "Build your own two sentences", steps=entries("what", "steps")),
            self.ask("part"),
            block("list", "Mistakes that beginners make", items=entries("what", "mistakes"), tone="mistakes"),
            block("list", "Remember", items=entries("what", "remember"), tone="remember"),
        ]
        cards = [("What is your project, in one sentence?", facts.decided("Introduction")["reason"][:300] or (about["text"] if about else "Only you can write this sentence: “It is a … for … that helps them to …”.")),
                 ("Which problem does your project solve?", facts.own("problem") or next((s["text"][0] for _, s in facts.written("problem", "goal")), "Not written down yet. Write it in this lesson, then it stands here.")),
                 ("Who uses your project?", facts.own("users") or next((s["text"][0] for _, s in facts.written("users")), "Not written down yet. Name one real kind of person.")),
                 ("In which order do you introduce a project?", "First the problem and the people, then what they can do, and only then the technology."),
                 ("How long is a good first answer to “Tell me about your project”?", "Half a minute. Then they ask about what interests them, and you talk about that."),
                 *([("What does your project keep?", f"{names(facts.things, 8)}.")] if facts.things else [])]
        checks = [
            Check(*MODEST),
            Check("An interviewer says: “Tell me about your project.” How do you begin?",
                  ["With the problem it solves, and for whom", "With the technologies, from the newest to the oldest", "With the folder structure", "With the hardest bug you had"],
                  ["Right. When people know what it is for, everything after that makes sense to them.", "The names mean nothing yet, because nobody knows what the project is for.",
                   "That is a detail for later, when somebody asks how it is built.", "It is a good story, but without the project itself nobody understands why it was hard."], 0),
            choose(facts, "Which of these does your project really keep in its database?", f"`{facts.things[0]}`", [f"`{w}`" for w in ("Invoice", "Appointment", "Playlist", "Ticket", "Vehicle", "Recipe") if w.lower() not in " ".join(facts.things).lower()],
                   "Your code reads or changes it.", "Nothing with this name was found in your project.") if facts.things else None,
        ]
        return {"blocks": blocks, "cards": cards, "checks": [c for c in checks if c]}

    def tour(self) -> dict:
        facts = self.facts
        blocks = [block("text", "Pages and requests", text=paragraphs("tour", "start")), block("example", "An example from everyday life", text=paragraphs("tour", "example"))]
        if facts.screens:
            blocks.append(self.pages(facts.screens, 20))
        for area in [a for a in facts.areas if a.routes]:
            table = self.requests(area.routes, 10)
            table["title"] = f"Everything about “{area.name}”" if area.name else "The rest"
            table.pop("after")
            blocks.append(table)
        loose = [r for r in facts.routes if not r["senders"]]
        if loose and len(loose) < len(facts.routes):
            blocks.append(block("note", "Look at these yourself", "you", text=[(f"For {_count(len(loose), 'request')}, nothing was found that sends them: {names([facts.title(r) for r in loose], 5)}. "
                                "That can be right, for example if another program uses them. It can also mean that they are left over. Find out which it is, because somebody may ask.")]))
        blocks += [block("steps", "Do this now", steps=entries("tour", "steps")), block("list", "Remember", items=entries("tour", "remember"), tone="remember")]
        cards = [("What is the difference between a page and a request?", "A page is what a visitor sees at an address. A request is a message from the browser to the server, and visitors don't see it.")]
        if facts.screens:
            cards.append(("How many pages does your project have, and which one is the start?", f"{_count(len(facts.screens), 'page')}. The first in the list is `{facts.screens[0]['address']}`."))
        if facts.routes:
            cards.append(("Which groups of requests does your server have?", ", ".join(f"{a.name} ({len(a.routes)})" for a in facts.areas if a.routes and a.name) + "."))
        cards += [(f"What does the page `{s['address']}` do?", row[2]) for s, row in zip(facts.screens[:4], self.pages(facts.screens[:4])["rows"], strict=False) if s["component"]]
        cards += [(f"What is `{facts.title(r)}` for?", capital(facts.purpose(r)) + ".") for r in facts.changing[:3]]
        checks = [choose(facts, f"What is the request `{facts.title(r)}` for?", capital(facts.purpose(r)), [capital(facts.purpose(o)) for o in facts.routes if facts.purpose(o) != facts.purpose(r)],
                         "The method says what happens, and the address says to what.", "That belongs to another request of your project.") for r in facts.changing[:2] or facts.routes[:1]]
        checks.append(Check("A visitor clicks a button, and a list appears without the page being loaded again. What happened?",
                            ["The browser sent a request in the background and showed the answer", "The server opened a new page that looks exactly like the old one", "The browser read the database itself", "Nothing was sent, the list came from the button"],
                            ["Right. That is what most requests of a modern website are.", "Then you would have seen the whole page load again.", "In nearly all projects a browser has to ask a server for data.", "A button has no data. It only starts something."], 0))
        checks.append(Check(*READING))
        return {"blocks": blocks, "cards": cards, "checks": [c for c in checks if c]}

    def example(self) -> dict:
        facts, route = self.facts, self.facts.busiest
        text = [block("text", "Behind one click", text=paragraphs("example", "start")), block("example", "An example from everyday life", text=paragraphs("example", "example"))]
        if not route:
            steps = [{"text": s["text"], "evidence": s["evidence"]} for s in facts.guide["example"]["steps"]]
            return {"blocks": [*text, block("facts", f"One example from your project: {facts.guide['example']['name']}", "code", facts=steps), block("list", "Remember", items=entries("example", "remember"), tone="remember")],
                    "cards": [("What happens between a click and the result?", "The browser runs a function. It asks for data or changes something, waits for the answer, and draws the screen again.")],
                    "checks": [Check(*WAITING)]}
        changes, reads = facts.changes(route), facts.reads(route)
        steps = [f"Somebody uses the page `{facts.pages_of(route)[0]}`." if facts.pages_of(route) else "Somebody uses the project in the browser.",
                 f"They want to {facts.purpose(route)}. So the browser writes a message to the server: `{facts.title(route)}`. That is a request."]
        if route["guards"]:
            steps.append(f"The server doesn't trust anybody. Before the work begins, {names([symbol(g) for g in route['guards']])} {'runs' if len(route['guards']) == 1 else 'run'}, like a doorman who looks at your ticket.")
        if route.get("handler"):
            steps.append(f"Now the real work starts, in the function {facts.handler(route)}.")
        if reads or changes:
            steps.append("It talks to the database: it " + " and ".join(([f"looks something up in {names(reads)}"] if reads else []) + ([f"writes something down in {names(changes)}"] if changes else [])) + ".")
        steps += ["The server sends an answer back. It also contains a number that says whether it worked, such as 200 for “fine” or 404 for “not found”.", "The browser reads the answer and changes what the person sees."]
        nodes = ["You click", f"`{facts.title(route)}`", *([names([symbol(g) for g in route["guards"]], 2)] if route["guards"] else []), *([f"`{facts.worker(route)}`"] if facts.worker(route) else []), *([names(changes or reads, 2)] if changes or reads else []), "The screen changes"]
        blocks = [*text, block("steps", f"In your project: {facts.purpose(route)}", "code", steps=steps), block("flow", basis="code", nodes=nodes),
                  block("text", "What if one step fails?", text=paragraphs("example", "fails")),
                  block("note", "Now you", text=paragraphs("example", "try")),
                  block("list", "Remember", items=entries("example", "remember"), tone="remember")]
        cards = [(f"What happens when somebody wants to {facts.purpose(route)}?", " ".join(facts.told(route))),
                 ("What are the stations of nearly every action on a website?", "Click, request, checks on the server, the function that does the work, the database, the answer, the new screen."),
                 ("How does the browser know whether it worked?", "Each answer has a number, the status: 2xx means it worked, 4xx means the request was wrong, 5xx means the server failed.")]
        cards += [("What is a request?", "A message from the browser to the server. It says what is wanted (the method), about what (the address), and sometimes brings data along."),
                  ("Who decides whether something is allowed, the browser or the server?", "The server. What runs in the browser can be changed by the visitor.")]
        checks = [Check(*WAITING), Check(*STATIONS)]
        checks.append(self.answer_check(route, f"does the work for `{facts.title(route)}`?"))
        return {"blocks": blocks, "cards": cards, "checks": [c for c in checks if c]}

    # --- technologies and architecture -----------------------------------

    def together(self) -> dict:
        facts = self.facts
        first = {t["purpose"]: t["name"] for t in reversed(facts.technologies)}
        nodes = [n for n in (facts.screen or ("The browser" if facts.web else ""), first.get("requests to servers") or first.get("data from servers"), facts.server if facts.server != facts.screen else "", next((t["name"] for t in facts.used_for("the database") if t["name"] != facts.database), ""), facts.database) if n]
        rows = [[t["name"], capital(t["purpose"]) + ".", t["what"]] for t in facts.technologies]
        sentences = [text for wanted, text in MEETINGS if all(any(t["purpose"] == p for t in facts.technologies) for p in wanted)]
        fill = {p: next(t["name"] for t in facts.technologies if t["purpose"] == p) for p in {t["purpose"] for t in facts.technologies}}
        blocks = [
            block("text", "A team, not a list", text=paragraphs("together", "start")),
            block("example", "An example from everyday life", text=paragraphs("together", "example")),
            block("table", "Who does what in your project", "code", head=["Technology", "Its job in your project", "What it is"], rows=rows),
            block("flow", "The main way through them", "code", nodes=nodes) if len(nodes) > 2 else None,
            block("list", "How they meet", items=[NAMES.sub(lambda m: fill[m.group(1)], s) for s in sentences]) if sentences else None,
            block("text", "How to say it in an interview", text=paragraphs("together", "say")),
            block("list", "Mistakes that beginners make", items=entries("together", "mistakes"), tone="mistakes"),
            block("list", "Remember", items=entries("together", "remember"), tone="remember"),
        ]
        cards = [(f"Which technology does your project use for {t['purpose']}?", f"{t['name']}. {t['what']}") for t in facts.technologies[:6]]
        cards.append(("How do you name your technologies in an interview?", "Along the way of the data, each with its job: what the visitor sees, what answers, and what keeps the data."))
        purposes = {t["purpose"] for t in facts.technologies}
        checks = [choose(facts, f"Which job does {t['name']} have in your project?", capital(t["purpose"]), [capital(p) for p in purposes if p != t["purpose"]], f"It is used for that in {t['evidence'][0]['path']}.", "Another technology does this in your project.") for t in facts.technologies[:2]]
        checks.append(Check("Somebody asks: “Why do you need so many technologies?” What is a good answer?",
                            ["Each one takes over one job, and I can say which", "More technologies make a project better, faster and safer", "The tutorial had them", "Large companies use them too"],
                            ["Right. Then name two of them with their jobs, and the interviewer sees that you understand the whole.", "Each one also has to be learned, updated and understood. More is a cost, not a value.",
                             "It may be true, but it doesn't say what they are for. Add the job of each one.", "Their problems are different from yours, so that is no reason."], 0))
        return {"blocks": blocks, "cards": cards, "checks": [c for c in checks if c]}

    def parts(self) -> dict:
        facts, parts = self.facts, self.facts.design["parts"]
        blocks = [block("text", "From the very beginning", text=paragraphs("parts", "start")), block("example", "An example from everyday life", text=paragraphs("parts", "example")),
                  block("flow", "Your project from above", "code", nodes=[p["name"] for p in parts if p["id"] != "outside"][:5])]
        for part in parts:
            blocks.append(block("part", part["name"], "code", text=part["text"], evidence=part["evidence"], fails=part["fails"], grows=part["grows"], idea=part["idea"]))
        busiest = facts.design.get("busiest")
        if busiest:
            blocks.append(block("facts", "Where it is busiest", "code", facts=[{"text": f"The page `{busiest['page']}` needs {_count(busiest['requests'], 'request')}" + (f" and reads {names(busiest['reads'])}." if busiest["reads"] else "."), "evidence": busiest["evidence"]}]))
        blocks += [block("text", "Why is it divided like this?", text=paragraphs("parts", "why")), block("text", "How to draw it in an interview", text=paragraphs("parts", "draw")),
                   block("links", "Go deeper", ids=["parts", "layers", "services", "scaling"]), block("list", "Remember", items=entries("parts", "remember"), tone="remember")]
        cards = [(f"What does this part of your project do: {p['name']}?", p["text"]) for p in parts] + [(f"What happens if this part fails: {p['name']}?", p["fails"]) for p in parts[:3]]
        checks = [Check(*TRUST)] if facts.server else []
        if len(parts) > 2:
            checks.append(choose(facts, f"“{parts[-1]['fails'].split('. ')[0]}.” Which part of your project is this about?", parts[-1]["name"], [p["name"] for p in parts[:-1]], "It describes what happens when this part is gone.", "When this part is gone, something else happens. Read its box again.", 2))
        return {"blocks": blocks, "cards": cards[:8], "checks": [c for c in checks if c]}

    def way(self) -> dict:
        facts, route = self.facts, self.facts.busiest
        proven = [{"text": f["text"], "evidence": f["evidence"]} for f in facts.facts_of(route)] or [{"text": t, "evidence": [place(route["path"], route["line"])] if n == 0 else []} for n, t in enumerate(facts.told(route)[:-1])]
        guard = next((g for g in route["guards"] if facts.explained(g)), "")
        blocks = [
            block("text", "The same way, now with a torch", text=paragraphs("way", "start")),
            block("facts", f"The stations of `{facts.title(route)}`", "code", facts=proven),
            self.shown(guard, f"The check before: `{symbol(guard)}`", 16) if guard else None,
            block("text", "What runs before the work", text=paragraphs("way", "guard")) if guard else None,
            self.shown(route["handler"], f"The work itself: `{symbol(route['handler'])}`"),
            block("say", "Say it out loud", "code", text=facts.told(route)),
            block("text", "How to practise this", text=paragraphs("way", "practise")),
            block("list", "Remember", items=entries("way", "remember"), tone="remember"),
        ]
        cards = [(f"Tell the way of `{facts.title(route)}`.", " ".join(facts.told(route))),
                 (f"In which file is `{facts.title(route)}` declared?", f"`{route['path']}`, line {route['line']}."),
                 (f"Which function answers `{facts.title(route)}`?", facts.handler(route) + ".")]
        if route["guards"]:
            cards.append((f"What runs before `{symbol(route['handler'])}`?", names([symbol(g) for g in route["guards"]]) + "."))
        sender = next(iter(route["senders"]), None)
        cards.append((f"Which code in the browser sends `{facts.title(route)}`?", f"`{symbol(sender['id'])}` in {file_name(sender['path'])}, line {sender['line']}.") if sender
                     else ("What do you do if you don't know which button sends a request?", "Search the code for its address, or open the network view of the browser and click."))
        cards.append(("Which three questions belong to each station of a request?", "What comes in? What goes out? What happens when it fails?"))
        found = [self.guard_check(route)] if route["guards"] else [Check(*STATIONS)]
        found.append(Check("You explain a request in an interview. In which order do you go?", ["The way the data goes: browser, checks, function, database, answer", "From the largest file to the smallest", "First the database with all its tables, because everything else depends on it", "In the order in which you wrote the files"],
                           ["Right. The listener can follow it, and you can't forget a station.", "The size of a file says nothing about what happens.", "Then the listener doesn't know yet who asks the database, and why.", "Only you know this order, and it doesn't explain anything."], 0, 2))
        return {"blocks": blocks, "cards": cards, "checks": [c for c in found if c]}

    # --- features -------------------------------------------------------

    def answer_check(self, route: dict, prompt: str) -> Check | None:
        """Which function answers? With Next.js, all of them are called GET or POST, so there the file is the answer."""
        facts = self.facts
        by_file = facts.worker(route) in METHODS or not facts.worker(route)

        def label(one: dict) -> str:
            return f"`{file_name(one['handler'].split('::')[0])}`" if by_file else f"`{facts.worker(one)}`" if facts.worker(one) else ""
        if not route.get("handler"):
            return None
        others = [label(r) for r in facts.routes if r.get("handler") and label(r)]
        thing = "file" if by_file else "function"
        return choose(facts, f"Which {thing} {prompt}", label(route), others, f"The address is connected with this {thing}.", f"This {thing} answers other requests.")

    def guard_check(self, route: dict) -> Check | None:
        """The checks of other requests can be wrong answers only if they don't run here as well."""
        own = {symbol(g) for g in route["guards"]}
        others = [f"`{symbol(s['id'])}`" for r in self.facts.routes for s in r["steps"] if symbol(s["id"]) not in own and s["id"] not in route["guards"]] + [f"`{self.facts.worker(r)}`" for r in self.facts.routes if self.facts.worker(r)]
        first = symbol(route["guards"][0])
        return choose(self.facts, f"Which function runs before the real work of `{self.facts.title(route)}`?", f"`{first}`", [o for o in others if o.strip("`") not in own], "It stands before the handler where the request is declared.", "It is used somewhere, but not as a check before this request.", 2)

    def feature(self, area: Area) -> dict:
        facts, routes = self.facts, area.routes
        ranked = sorted((r for r in routes if r.get("handler")), key=lambda r: -(3 * bool(facts.changes(r)) + 2 * bool(r["guards"]) + bool(r["senders"]) + min(3, len(r["steps"])) + 3 * (facts.purpose(r) in ("log in", "sign up", "upload a file")) + (r["method"] == "POST")))
        shown = ranked[:1] + [r for r in ranked[1:] if r["method"] != ranked[0]["method"] or facts.purpose(r) in ("log in", "sign up")][:1 if area.name else 2]
        what = f"“{area.name}”" if area.name else "these smaller features"
        blocks = [block("text", f"What is {what} about?", text=self.introduction(area))]
        if area.screens:
            blocks.append(self.pages(area.screens, 8))
        if routes:
            blocks.append(self.requests(routes))
        changed = list(dict.fromkeys(t for r in routes for t in facts.changes(r)))
        for number, route in enumerate(shown):
            proven = [{"text": f["text"], "evidence": f["evidence"]} for f in facts.facts_of(route)]
            blocks.append(block("say", f"Behind the scenes: {facts.purpose(route)}", "code", text=facts.told(route)))
            if proven and number == 0:
                blocks.append(block("facts", "The proof, station by station", "code", facts=proven[:8]))
            blocks.append(self.shown(route["handler"], f"Line by line: {facts.handler(route)}", 22 if number == 0 else 14))
        refused = [x | {"says": f"{f'`{facts.worker(r)}`: ' if facts.worker(r) else ''}{x['says']}"} for r in shown for x in facts.refusals(r)][:5]
        if refused:
            blocks.append(block("facts", "What happens when something is wrong?", "code", facts=[{"text": x["says"], "evidence": [place(x["path"], x["line"], x["text"])]} for x in refused], after="Each of these lines stops the work. The browser gets the status and should tell the visitor what to do."))
        elif shown:
            blocks.append(block("note", "What happens when something is wrong?", "you", text=["CodeTrace found no line in these functions that answers with an error status. Errors may be handled in one central place, or not at all. Open the function and find out, because “what if it fails?” is a very common question."]))
        for screen in [] if shown else area.screens[:2]:
            blocks.append(self.shown(screen["component"], f"Line by line: `{symbol(screen['component'])}`", 20))
            proven = [{"text": f["text"], "evidence": f["evidence"]} for f in facts.facts_of(screen)]
            if proven:
                blocks.append(block("facts", f"What belongs to `{screen['address']}`", "code", facts=proven[:8]))
        behind = [x for x, needed in (("http", routes), ("rest", len(routes) > 2), ("middleware", any(r["guards"] for r in routes)), ("validation", any(r["method"] != "GET" for r in routes)), ("orm", changed), ("permissions", any(r["guards"] for r in routes)), ("components", area.screens), ("state", area.screens)) if needed]
        blocks += [block("links", "The ideas behind it", ids=behind), block("steps", "Questions you should be able to answer now", steps=self.wondered(area, shown, changed)),
                   block("list", "Remember", items=self.kept(area, shown, changed), tone="remember")]
        cards, checks = self.practised(area, shown, changed)
        return {"blocks": blocks, "cards": cards, "checks": checks}

    def kept(self, area: Area, shown: list[dict], changed: list[str]) -> list[str]:
        """What somebody should still know tomorrow."""
        facts = self.facts
        found = [f"To {facts.purpose(r)}: `{facts.title(r)}`, answered by {facts.handler(r)}." for r in shown]
        found += [f"The page `{s['address']}` is made by `{symbol(s['component'])}`." for s in ([] if shown else area.screens[:3]) if s["component"]]
        if changed:
            found.append(f"Here {names(changed)} can change in the database, so mistakes here cost data.")
        guards = list(dict.fromkeys(symbol(g) for r in area.routes for g in r["guards"]))
        if guards:
            found.append(f"{names(guards)} decide{'s' if len(guards) == 1 else ''} who may do what here.")
        return [*found, "Tell it from the click to the answer, and say what happens when a station refuses."]

    def introduction(self, area: Area) -> list[str]:
        facts, routes = self.facts, area.routes
        purposes = list(dict.fromkeys(facts.purpose(r) for r in routes))
        text = []
        if purposes:
            text.append(f"This part of your project lets people {_list(purposes, 6)}." if any(r["senders"] for r in routes) else f"This part of your server can {_list(purposes, 6)}.")
        if area.screens:
            text.append(f"{capital(_count(len(area.screens), 'page'))} belong{'s' if len(area.screens) == 1 else ''} to it: {names([s['address'] for s in area.screens], 5)}.")
        guards = list(dict.fromkeys(symbol(g) for r in routes for g in r["guards"]))
        open_ones = [r for r in routes if not r["guards"]]
        if guards:
            text.append(f"Not everybody may do everything here. For {len(routes) - len(open_ones)} of {_count(len(routes), 'request')}, a check runs first: {names(guards)}." + (f" The others are open, such as `{facts.title(open_ones[0])}`." if open_ones else ""))
        text.append("Read the table first, then follow one request behind the scenes. You don't have to remember every line. You should know which function does the work, what it reads or changes, and what happens when something is wrong.")
        return text

    def wondered(self, area: Area, shown: list[dict], changed: list[str]) -> list[str]:
        found = [f"What can a person do with {f'“{area.name}”' if area.name else 'these features'}? Say it without any technical word."]
        found += [f"What happens step by step when somebody wants to {self.facts.purpose(r)}?" for r in shown[:1]]
        if any(r["guards"] for r in area.routes):
            found.append("Who may do this, and which function checks it?")
        if changed:
            found.append(f"What changes in {names(changed)}, and what if the server stops in the middle?")
        return [*found, "What does a visitor see when it fails?"]

    def practised(self, area: Area, shown: list[dict], changed: list[str]) -> tuple[list[tuple[str, str]], list[Check]]:
        facts = self.facts
        cards = [(f"What happens when somebody wants to {facts.purpose(r)}?", " ".join(facts.told(r))) for r in shown]
        cards += [(f"Which function answers `{facts.title(r)}`?", facts.handler(r) + ".") for r in area.routes if facts.worker(r)][:3]
        if changed:
            cards.append((f"What does the feature “{area.name or 'more'}” change in the database?", names(changed) + "."))
        guarded = [r for r in area.routes if r["guards"]]
        if guarded:
            cards.append((f"What runs before `{facts.title(guarded[0])}`?", names([symbol(g) for g in guarded[0]["guards"]]) + "."))
        cards += [(f"Which component shows the page `{s['address']}`?", f"`{symbol(s['component'])}`.") for s in area.screens if s["component"]][:3]
        checks = [self.answer_check(r, f"does the work when somebody wants to {facts.purpose(r)} (`{facts.title(r)}`)?") for r in shown]
        checks += [self.guard_check(r) for r in guarded[:1]]
        if shown and facts.changes(shown[0]) and len(facts.things) > 2:
            right = facts.changes(shown[0])
            checks.append(choose(facts, f"What can change in the database with `{facts.title(shown[0])}`?", f"`{right[0]}`", [f"`{t}`" for t in facts.things if t not in right], f"`{symbol(shown[0]['handler'])}` leads to a line that writes it.", "No line was found that changes this here.", 2))
        cards += [(f"What does the page `{s['address']}` do?", row[2]) for s, row in zip(area.screens[:3], self.pages(area.screens[:3])["rows"], strict=False)] if len(cards) < 7 else []
        cards += [(f"Where is `{facts.title(r)}` declared?", f"In `{r['path']}`, line {r['line']}.") for r in area.routes[:2]] if len(cards) < 5 else []
        cards.append(("What should you know about each of your features?", "What a person can do with it, who may, which function does the work, what it changes, and what happens when it fails."))
        titles = {s["address"]: s for s in facts.screens}
        for screen in area.screens[:1]:
            if screen["component"]:
                checks.append(choose(facts, f"Somebody opens `{screen['address']}`. Which component do they see?", f"`{symbol(screen['component'])}`", [f"`{symbol(s['component'])}`" for s in titles.values() if s["component"]], "The list of pages connects this address with it.", "It belongs to another address."))
        kept = [c for c in checks if c]
        general = [Check(*c) for c in FEATURES]
        random.Random(area.name).shuffle(general)
        return list(dict.fromkeys(cards))[:9], kept + general[: max(1, 3 - len(kept))]

    # --- data and code --------------------------------------------------

    def data(self) -> dict:
        facts = self.facts
        things = facts.design.get("things") or []
        rows = [[f"`{t['name']}`", self.uses(t["read"]), self.uses(t["changed"])] for t in things[:MOST_ROWS]] or [[f"`{m['name']}`", f"In {_count(m['read'] + m['query'], 'place')}", f"In {_count(m['write'] + m['delete'], 'place')}"] for m in facts.models[:MOST_ROWS]]
        described = {name: f["path"] for part in facts.guide.get("parts") or [] for f in part["files"] for name in facts.things if f"Describes how `{name}`" in f["text"]}
        blocks = [block("text", "From the very beginning", text=paragraphs("data", "start")), block("example", "An example from everyday life", text=paragraphs("data", "example")),
                  block("table", "What is kept, and who uses it", "code", head=["Data", "Read by", "Changed by"], rows=rows, more=max(0, max(len(things), len(facts.models)) - MOST_ROWS))]
        for name, path in list(described.items())[:3]:
            shown = facts.excerpt(path)
            if shown:
                blocks.append(block("code", f"The description of `{name}`", "code", **shown, after="Read one line after the other: what is the field called, and what may stand in it? Which one points to another kind of data?"))
            for one in (facts.file(path) or {}).get("symbols", [])[:3]:
                if one["kind"] in ("function", "method") and one["end"] - one["line"] < 20:
                    blocks.append(self.shown(one["id"], f"What it can do itself: `{symbol(one['id'])}`", 12))
        deleted = [m for m in facts.models if m["delete"]]
        blocks += [
            block("facts", "What can disappear", "code", facts=[{"text": f"Your code deletes `{m['name']}` in {_count(m['delete'], 'place')}. Ask yourself what else pointed to it.", "evidence": []} for m in deleted[:4]]) if deleted else None,
            block("steps", "Learn your data like this", steps=entries("data", "steps")),
            block("links", "Go deeper", ids=["models", "relations", "orm", "indexes", "transactions"]),
            block("list", "Remember", items=entries("data", "remember"), tone="remember"),
        ]
        cards = [(f"Who changes `{t['name']}` in your project?", self.uses(t["changed"], 5)) for t in things[:4]]
        cards += [("What does your project keep, and where?", f"{names(facts.things, 8)}" + (f" in {facts.database}." if facts.database else ".")), ("Which questions should you be able to answer for each kind of data?", "What it describes, who reads it, who may change it, and what belongs to it.")]
        checks = []
        for thing in [t for t in things if t["changed"]][:2]:
            by = {u["name"] for u in thing["changed"]}
            others = [f"`{facts.title(r)}`" for r in facts.routes if facts.title(r) not in by and thing["name"] not in facts.changes(r) and not r["gaps"]]
            checks.append(choose(facts, f"Which of these can change `{thing['name']}`?", f"`{thing['changed'][0]['name']}`", others, "A line was found that writes it.", "No line was found that changes it from here.", 2))
        checks += [Check(*SURVIVES), Check(*COPIES)]
        return {"blocks": blocks, "cards": cards, "checks": [c for c in checks if c]}

    def uses(self, found: list[dict], most: int = 3) -> str:
        return names([u["name"] for u in found], most) if found else "Nothing was found"

    def files(self) -> dict:
        facts = self.facts
        first, parts = facts.guide.get("first") or [], facts.guide.get("parts") or []
        example = next((f"{f['path']}::{s['name']}" for f in first for s in (facts.file(f["path"]) or {}).get("symbols", []) if s["kind"] == "function" and 5 < s["end"] - s["line"] < 30 and facts.explained(f"{f['path']}::{s['name']}")), "")
        blocks = [block("text", "You don't have to know everything", text=paragraphs("files", "start")),
                  block("facts", "Read these first, in this order", "code", facts=[{"text": f["text"], "evidence": [place(f["path"], f["line"])]} for f in first]) if first else None,
                  block("table", "The parts of your project", "code", head=["Part", "What it is for", "Files", "For example"], rows=[[p["name"], p["about"], str(p["total"]), names([file_name(f["path"]) for f in p["files"]], 3) if p["files"] else ""] for p in parts]) if parts else None,
                  self.shown(example, f"Practise with this one: `{symbol(example)}`", 18) if example else None,
                  block("steps", "How to explain a file that you haven't seen for months", steps=entries("files", "steps")),
                  block("text", "“Did you write this yourself?”", text=paragraphs("files", "honest")), self.ask("part"),
                  block("list", "Remember", items=entries("files", "remember"), tone="remember")]
        cards = [(f"Why should you know `{file_name(f['path'])}`?", f["text"]) for f in first[:6]] + [("How do you explain a file in one minute?", "What it is for, who uses it, what it needs, and then one important function."),
                 ("What do the first lines of a file tell you?", "What it gets from other files and packages. So you know what it works with, before you read the rest."),
                 ("Must you know every file by heart?", "No. Know where to begin, where to look, and how to read a file that you have forgotten."),
                 ("How do you find where something happens in unknown code?", "Search for a word that a visitor sees or for the address of the request, and follow the calls from there."),
                 ("What do you say about code that isn't yours?", "Say openly where it comes from, and be able to explain it anyway.")]
        checks = [choose(facts, f"Where would you look for this: “{f['text']}”", f"`{file_name(f['path'])}`", [f"`{file_name(o['path'])}`" for o in first if o["text"] != f["text"]], "This is the file.", "This file has another job in your project.") for f in first[:2]]
        checks.append(Check("An interviewer opens a file that you don't remember. What do you do?", ["I read the names and the imports, and say aloud what I think it does", "I say that I don't know this file, and wait until they open one that I know better", "I guess something that sounds right", "I say that a friend wrote it"],
                            ["Right. Interviewers want to see how you think. Reading aloud is normal work.", "That ends the conversation. Show how you find out.", "They have the code in front of them, so a wrong guess costs you their trust.", "Say it if it's true, but then still explain what it does."], 0, 2))
        checks.append(Check(*FOREIGN))
        return {"blocks": blocks, "cards": cards, "checks": [c for c in checks if c]}

    def decisions(self) -> dict:
        facts = self.facts
        chosen = facts.technologies[0]
        blocks = [block("text", "What they really want to know", text=paragraphs("decisions", "start")), block("steps", "Three parts of a good answer", steps=entries("decisions", "steps")),
                  block("example", f"How it could sound: {chosen['name']}", text=[f"“I used {chosen['name']} for {chosen['purpose']}. {chosen['why']} I could also have used something else: {chosen['instead']}. The price is this: {chosen['cost']}”",
                                                                     "These reasons are general ones, which many people would give. Take them only if they were yours too. If you chose it because you knew it already, say that, and then say what it costs."]),
                  block("text", "Decisions that aren't about technology", text=paragraphs("decisions", "others"))]
        blocks += [block("ask", f"Why {t['name']}?", "you", topic=t["name"], saved=facts.decided(t["name"])["reason"], text=[f"It is used for {t['purpose']}. A drawback that others name: {t['cost']}"]) for t in facts.technologies[:5]]
        blocks += [block("list", "Mistakes that beginners make", items=entries("decisions", "mistakes"), tone="mistakes"), block("list", "Remember", items=entries("decisions", "remember"), tone="remember")]
        cards = [("Which three parts does an answer to “why did you use this?” have?", "Your reason, one real alternative, and one drawback of your choice."),
                 *((f"Why {t['name']}, and what does it cost you?", (facts.decided(t["name"])["reason"] or f"Your own reason isn't written down yet. Others say: {t['why']}") + f" The price: {facts.decided(t['name'])['drawback'] or t['cost']}") for t in facts.technologies[:6])]
        checks = [Check("“Why did you use this database?” You only knew this one. What do you say?", ["“I knew it already, and it does the job. With many joined tables I would look at others again.”", "“It is the best database. It is faster and safer than all the others, so there was no reason to look any further.”", "“Everybody uses it.”", "“I compared twelve databases.”"],
                        ["Right. It is honest, and it shows that you know a limit of your choice.", "No database is the best for everything. The next question will be: “Best at what?”", "That says nothing about your project.", "If it isn't true, one question about the second one is enough to find out."], 0, 2),
                  Check("Why do interviewers ask for a drawback of your own choice?", ["To see whether you understand it, and don't only admire it", "To make you nervous, and see how you behave then", "To make you change your project", "Because they dislike your choice"],
                        ["Right. Everything has a price. Who can name it has thought about it.", "It feels like that, but the question is an invitation.", "Nobody expects that you change anything.", "They would ask the same about any other choice."], 0, 2)]
        return {"blocks": blocks, "cards": cards, "checks": checks}

    # --- trouble and future ----------------------------------------------

    def failures(self) -> dict:
        facts = self.facts
        rows = [(facts.title(r), x) for r in sorted(facts.routes, key=lambda r: -len(r["data"])) for x in facts.refusals(r)[:2]]
        parts = facts.design.get("parts") or []
        blocks = [block("text", "Everything fails sometimes", text=paragraphs("failures", "start")), block("example", "An example from everyday life", text=paragraphs("failures", "example")),
                  block("list", "If a whole part is gone", "general", items=[f"**{p['name']}:** {p['fails']}" for p in parts]) if parts else None]
        if rows:
            seen, answers = set(), []
            for title, x in rows:
                if (x["path"], x["line"]) not in seen and len(answers) < 10:
                    seen.add((x["path"], x["line"]))
                    answers.append({"text": f"`{title}`: {x['says']}", "evidence": [place(x["path"], x["line"], x["text"])]})
            blocks.append(block("facts", "Where your code says no", "code", facts=answers, after="Can you say for each one what a person sees on the screen? If not, try it out: send a wrong password, or open an address that doesn't exist."))
        elif facts.routes:
            blocks.append(block("note", "No error answers were found", "better", text=["CodeTrace found no line in your request functions that answers with an error status. Maybe one central place does it. If not, a visitor gets a general error for every small mistake. That would be a good first improvement."]))
        if facts.settings:
            blocks.append(block("facts", "What must be there before it starts", "code", facts=[{"text": f"`{s['name']}` comes from outside the code. Do you know what happens if it is missing?", "evidence": s["places"][:1]} for s in facts.settings[:5]]))
        blocks += [block("steps", "How to find the reason for an error", steps=entries("failures", "steps")), block("links", "Go deeper", ids=["errors", "failures", "watching", "tests"]),
                   block("list", "Remember", items=entries("failures", "remember"), tone="remember")]
        cards = [(f"What happens in your project if this is gone: {p['name']}?", p["fails"]) for p in parts[:4]]
        cards += [("What is the difference between a 4xx and a 5xx answer?", "4xx: the request was wrong, so the visitor can do something about it. 5xx: the server failed, so you have to do something."),
                  ("How do you find the reason for an error?", "Make it happen again, read the message, find the last thing that was right, change one thing, and try again.")]
        checks = [Check("A visitor types a wrong password. Which kind of answer is right?", ["401, with a message that doesn't say which of the two was wrong", "500, because the login has failed and the server couldn't do its work", "200, with an empty page", "No answer at all"],
                        ["Right. It is a normal case, not a fault. And the message doesn't help somebody who tries addresses.", "500 means that the server itself has a fault. Here it did its job.", "200 means it worked. Then the browser can't know that something was wrong.", "Then the visitor waits, and tries again and again."], 0, 2),
                  Check("Your server can't reach the database. What should a visitor see?", ["A short message that something went wrong and that they can try again", "The complete error with the address of the database, so that they can report it", "An endless loading sign", "A blank page"],
                        ["Right. The details belong into the log, where only you can read them.", "Strangers learn how your system is built, and the visitor can't do anything with it.", "Nobody knows whether it still works on it. Set a limit for waiting.", "People think it is broken for good, and leave."], 0, 2)]
        return {"blocks": blocks, "cards": cards, "checks": checks}

    def challenge(self) -> dict:
        facts = self.facts
        typical = [text for text, wanted in TYPICAL if wanted(facts)][:6]
        blocks = [block("text", "Why they ask this", text=paragraphs("challenge", "start")), self.quoted("What your documents say about problems", "challenges", most=8),
                  block("steps", "A good story has five parts", steps=entries("challenge", "steps")), block("example", "A story from another project", text=paragraphs("challenge", "example")),
                  block("list", "Does one of these sound familiar?", "general", items=typical) if typical else None,
                  block("note", "Only if it happened to you", "you", text=paragraphs("challenge", "honest")), self.ask("hardest"),
                  block("steps", "If you can't remember one", steps=entries("challenge", "search")),
                  block("list", "Mistakes that beginners make", items=entries("challenge", "mistakes"), tone="mistakes"), block("list", "Remember", items=entries("challenge", "remember"), tone="remember")]
        cards = [("Which five parts does a story about a problem have?", "What you wanted, what went wrong, how you found the reason, what you changed, and what you learned."),
                 ("What was the hardest problem in your project?", facts.own("hardest") or "Not written down yet. Write it in this lesson, then it stands here."),
                 ("What makes a small problem a good story?", "How you searched for the reason. A clear search is worth more than a spectacular bug."),
                 ("Why is “I had no problems” a bad answer?", "Everybody has some. It sounds as if you didn't notice them, or didn't write the code."),
                 ("May you tell a problem that you didn't have?", "No. The next question is about details, and then it shows.")]
        checks = [Check("Which of these is the best beginning for the story of a bug?", ["“Orders sometimes had the wrong total, but only when two people bought at once.”", "“I had many bugs in this project, but in the end I was able to solve all of them.”", "“The code was very complex.”", "“Stack Overflow had the answer.”"],
                        ["Right. It is one concrete thing, and everybody wants to know how it goes on.", "That isn't a story yet. Choose one of them.", "That is an opinion. Say what happened.", "Using it is fine, but it is the end of a search. Say first what you searched for."], 0, 2),
                  Check("You fixed a bug by trying things until it worked, and never found out why. What do you do before the interview?", ["Go back, and find out why the change helped", "Choose a more impressive bug that somebody described on the internet", "Say that it was a problem of the library", "Leave the subject out and hope that nobody asks"],
                        ["Right. An hour of reading turns a lucky fix into something you can explain.", "The first question about details would show it.", "Maybe it was. But then you should be able to say what exactly.", "It is one of the most common questions, so somebody will ask."], 0, 3)]
        return {"blocks": blocks, "cards": cards, "checks": checks}

    def limits(self) -> dict:
        facts = self.facts
        tight = facts.design.get("tight") or []
        found = [{"text": f"**{t['title']}.** {t['text']}", "evidence": t["evidence"], "better": t["better"], "idea": t["idea"]} for t in tight]
        found += [{"text": f["text"], "evidence": f["evidence"], "better": f["ask"], "idea": ""} for f in facts.findings if not any(f["text"] in t["text"] for t in found)][:8]
        blocks = [block("text", "Every project has limits", text=paragraphs("limits", "start")), self.quoted("What you wrote about limits", "limits", most=8),
                  block("facts", "What the code shows", "code", facts=found, after="These are observations, not grades. Some of them are perfectly fine for a project of this size. What counts is that you know them.") if found
                  else block("note", "CodeTrace found nothing striking", "code", text=["That doesn't mean that there are no limits. Ask yourself what happens with a thousand people at once, with a very slow connection, and when somebody enters nonsense."]),
                  block("steps", "How to say it well", steps=entries("limits", "steps")), block("example", "How it sounds", text=paragraphs("limits", "example")),
                  block("links", "Go deeper", ids=["scaling", "cache", "numbers", "limits", "pages"]),
                  block("list", "Remember", items=entries("limits", "remember"), tone="remember")]
        cards = [(f"What is a limit of your project, and what would help? ({t['title']})", f"{t['text']} {t['better']}") for t in tight[:5]]
        cards += [("When is a limit all right?", "When it only hurts with many more people or data than the project has, and removing it now would cost more than it brings."),
                  ("What is the difference between a limit and a bug?", "A bug does something wrong today. A limit works today, and stops working well when something grows."),
                  ("Which question follows after every limit that you name?", "“And what would you do about it?” So prepare both together."),
                  ("How do you talk about a limit?", "Name it, say when it becomes a problem, and say what you would do then."), ("Why should you name limits yourself?", "Because it shows that you understand your project. If the interviewer finds them first, it looks as if you didn't know.")]
        checks = [Check("“What is the weakest point of your project?” Which answer is best?", ["“All orders are loaded at once. With ten thousand that gets slow, so I would load them in pages.”", "“It has no weak points. I tested everything several times, and nobody has complained about anything so far.”", "“I didn't have enough time.”", "“Everything could be better.”"],
                        ["Right. It names the limit, when it hurts, and the way out.", "Every project has some. The next minutes will be about finding them.", "That may be the reason, but it isn't the weak point.", "That is true for everything and says nothing about yours."], 0, 2),
                  Check("Your project loads a complete list at once. When is that a problem?", ["When the list keeps growing", "Always, because it is a serious mistake", "Never, computers are fast", "Only with a slow programming language"],
                        ["Right. With fifty entries nobody notices it. A limit depends on the amount.", "For a short list it is the simplest solution, and simple is good.", "At some point the database, the network and the browser all have to work for it.", "The time is lost on the way between database, server and browser, in every language."], 0, 2)]
        return {"blocks": blocks, "cards": cards, "checks": checks}

    def following(self) -> dict:
        facts = self.facts
        ideas = [i for i in facts.learned.values() if i["state"] == "next"]
        blocks = [block("text", "Why they ask this", text=paragraphs("next", "start")), self.quoted("What you planned yourself", "future", most=10),
                  block("facts", "What would fit your project", "better", facts=[{"text": " ".join(i["text"]), "evidence": i["evidence"], "better": "", "idea": i["id"]} for i in ideas[:8]]) if ideas else None,
                  block("steps", "How to choose one", steps=entries("next", "steps")), block("example", "How it sounds", text=paragraphs("next", "example")), self.ask("next"),
                  block("list", "Mistakes that beginners make", items=entries("next", "mistakes"), tone="mistakes"), block("list", "Remember", items=entries("next", "remember"), tone="remember")]
        cards = [("What would you improve next, and why first?", facts.own("next") or next((s["text"][0] for _, s in facts.written("future")), "Not written down yet. Write it in this lesson, then it stands here.")),
                 ("How do you choose what to do next?", "By what helps the people who use it most, compared with how much work it is."),
                 ("What do you say about an idea that you haven't built?", "“I would …”, never “I did …”. And say what has to change for it."),
                 ("Which question follows after “I would add a cache”?", "“How do you know that you need one?” So say first what is slow, and how you would measure it."),
                 ("When is “more technology” the wrong next step?", "When nobody has the problem that it solves.")]
        checks = [Check("What is the best next step for a project that ten people use?", ["What these ten people miss most", "Dividing it into several small services", "A cache in front of everything", "Moving it to another programming language"],
                        ["Right. With ten people, the use counts more than the load.", "That solves a problem of large teams, and makes everything else harder.", "Nothing is slow yet, so there is nothing to gain.", "The people who use it wouldn't notice anything."], 0, 2),
                  Check("You say: “I would add artificial intelligence.” What is missing?", ["Which problem it would solve for whom", "The exact name and version of the model", "The price of the servers", "Nothing, it always sounds good"],
                        ["Right. Without a problem, it is only a fashion word.", "That comes much later.", "That matters too, but first it needs a purpose.", "It is the answer that interviewers have heard most often."], 0, 2)]
        return {"blocks": blocks, "cards": cards, "checks": checks}


MODEST = ("“It is only a small project, nothing special.” Why is this a bad first sentence?",
          ["It makes the project small before anybody has seen it", "It is too short for a first sentence in an interview", "Interviewers only invite people with large projects", "It isn't allowed to talk about the size"],
          ["Right. Say what it does and for whom, and let them judge.", "Short is good. The content is the problem.", "Most projects of students are small, and everybody knows that.", "You may, if it helps to understand something."], 0)
COPIES = ("The name of a person stands in three places of your data. What can go wrong?",
          ["One of them is changed and the others aren't", "The database refuses to store the same text three times", "The name takes up too much space", "Nothing, more copies are safer"],
          ["Right. Then nobody knows which one is true. Keep it once, and point to it.", "It has no problem with that. That is why nobody warns you.", "A few letters don't matter.", "That is true for backups, but not for data that changes."], 0, 2)
STATIONS = ("A request passes a check, then a function, then the database. The check says no. What happens to the other two?",
            ["They don't run, and the browser gets the refusal", "They run, but the result is thrown away", "Only the database is asked, to be on the safe side", "The browser runs them instead"],
            ["Right. That is why the check stands at the front.", "Then something would already have been changed.", "The check is there so that nobody reaches it.", "The browser doesn't have this code."], 0)
READING = ("You see `DELETE /api/comments/12` in a list of requests. What can you say about it without knowing the project?",
           ["It removes the comment with the number 12", "It removes twelve comments", "It shows the comments that were deleted on the 12th", "It removes the page for comments"],
           ["Right. The method says what happens, and the address says to what. Whether it really does so stands in the code.", "The number in an address nearly always names one entry.", "Showing something would be `GET`.", "The word after `api` names the kind of data, not a page."], 0)
FOREIGN = ("Half of your project comes from a template. How do you talk about it?",
           ["I say which half, and can explain both", "I only say it when somebody asks for the source of a certain file", "I say that I wrote everything myself", "I leave this project out"],
           ["Right. Nobody minds a template. They mind being told something wrong.", "It is better to say it yourself, before it looks like a secret.", "One look at the history of the project is enough to see that it isn't so.", "That would be a pity, if you understand it and changed it."], 0, 2)
# Questions that fit every feature.
FEATURES = (
    ("You want to explain a feature in one sentence. What does this sentence contain?",
     ["What a person can do with it, and why they want to", "The names of all files that belong to it", "The number of its requests and how fast they are", "The library that it uses"],
     ["Right. How it works comes after that, when somebody asks.", "They help when you search for something, but they explain nothing.", "This is a detail for later.", "The library is a means. Begin with the purpose."], 0, 2),
    ("A feature works in your tests. Which case do you try next?",
     ["An empty input, a wrong one, and one from somebody who isn't logged in", "The same input once more, to be sure that it wasn't luck the first time", "A larger screen", "Another browser"],
     ["Right. That is where features break in real life.", "It will do the same again. New cases show new mistakes.", "That is about the look, and not about what it does.", "Useful, but most mistakes don't depend on the browser."], 0, 2),
    ("Somebody asks a question about a feature that you can't answer. What is best?",
     ["I say what I know, and where in the code I would look for the rest", "I describe how it is usually done, as if it were so here", "I change the subject to a feature that I know better", "I say nothing"],
     ["Right. Nobody knows everything by heart, and finding out is part of the work.", "If it turns out to be different, they doubt everything else as well.", "They will notice it, and come back.", "Then they don't know how you think."], 0, 2),
    ("Something is changed on the server. When may the page show the new value?",
     ["When the answer says that it worked, or earlier if it can take it back", "At once, because servers nearly always succeed", "After one second, because that is long enough", "Only after loading the page again"],
     ["Right. Showing it at once feels fast, but then a refusal has to be handled too.", "Nearly always isn't always. Then the page shows something that isn't true.", "A slow connection needs longer, and a refusal never becomes a success.", "It works, but nobody likes to wait for a whole page."], 0, 2),
)
# For lessons about small projects, where the code alone doesn't give enough to remember.
SPARE = {
    "your-tour": [("How do you get to know a project that you haven't seen for a year?", "Start it, click through every page, and only then open the code of one page."),
                  ("Why click through the project before you read the code?", "Because you then know what the code is supposed to do. Without that, you only see lines."),
                  ("What does the network view of the browser show?", "Every request that the page sends, and the answer that comes back.")],
    "your-failures": [("Who should see the details of an error, and who a friendly sentence?", "The details go into the log, for you. The visitor gets a sentence that says what they can do now."),
                      ("What is worse than an error message?", "No message at all. Then the page waits forever, or shows something that isn't true."),
                      ("How do you find out what a visitor sees when something fails?", "Make it fail on purpose: stop the server, switch the connection off, or send something empty.")],
    "your-decisions": [("Is “I already knew it” a good reason for a technology?", "Yes, if you can also say what it costs you, and when you would choose something else."),
                       ("What do you say if the decision came from a course or a template?", "Exactly that, and then why it was reasonable, or what you would choose today."),
                       ("Why do interviewers ask about the price of a decision?", "Everything has one. Whoever knows it has really chosen, and not only followed somebody.")],
    "your-parts": [("What makes something a part of its own?", "It has one clear job, and it could be replaced without rewriting the others."),
                   ("Which three things do you say about each part?", "What it does, whom it talks to, and what happens if it stops."),
                   ("Why are rules checked on the server and not in the browser?", "Because visitors can change everything that runs in their own browser."),
                   ("How do you begin to draw an architecture?", "With the person who uses it, and then along the way of the data.")],
}
METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE")
WAITING = ("A person clicks “Save”. What must have happened before the screen says “Saved”?",
           ["The server has answered that it worked", "The button was pressed", "The request was sent to the server by the browser", "The page was loaded again"],
           ["Right. Only the answer proves it.", "That is only the beginning. The connection may be gone.", "Sent isn't received, and received isn't saved.", "That isn't necessary, and it proves nothing."], 0)
TRUST = ("The browser already checks that a price isn't negative. Why should the server check it again?",
         ["Anybody can send a request without using your page", "Browsers sometimes calculate wrongly with prices", "It is faster on the server", "It isn't necessary"],
         ["Right. What runs in the browser belongs to the visitor, who can change it or leave it out.", "They calculate well. That isn't the point.", "It is even slower, because the message has to travel. But it is safe.", "Then everybody could buy for minus ten."], 0, 2)
SURVIVES = ("The server is switched off and on again. What is still there?",
            ["What was saved in the database", "All variables and lists of the program", "What was shown on the screen of the server", "Everything, a computer forgets nothing"],
            ["Right. The database writes to the disk.", "They are in the memory, which is empty after a restart.", "A screen only shows, it doesn't keep.", "The memory is fast, but it forgets everything without power."], 0)


def _has(*purposes: str) -> Callable[[Facts], bool]:
    return lambda facts: all(facts.used_for(p) for p in purposes)


# Problems that many people have with such a project. They are shown as questions, never as something that happened here.
TYPICAL = (
    ("**The browser refuses the answer of your own server** (“blocked by CORS policy”). Page and server had different addresses, and the server had to allow the page.", lambda f: bool(f.screen and f.server and f.server != f.screen)),
    ("**The screen shows old data** or nothing, because it was drawn before the answer had arrived.", lambda f: bool(f.screen and (f.routes or f.data))),
    ("**`req.body` is undefined.** The line that reads JSON was missing, or stood below the routes.", lambda f: f.server == "Express"),
    ("**A login works, but is gone after reloading the page.** The token was kept in a variable, and not in a cookie or in the storage of the browser.", _has("logins")),
    ("**A page gets slower with every entry.** It loaded everything at once, or asked the database once for each line.", lambda f: f.data),
    ("**It works on your computer, but not on the server.** A setting was missing there, or an address still said `localhost`.", lambda f: bool(f.settings) or f.web),
    ("**An effect runs again and again**, because it changes something that starts it.", lambda f: f.found("effects")),
    ("**Two people change the same thing at once**, and one of the changes is lost.", lambda f: bool(f.changing) and f.data),
    ("**A password or key was committed** to Git, and had to be replaced.", lambda f: bool(f.settings)),
    ("**Nobody understood the code any more** after a few weeks, because one function did everything.", lambda f: any(x["kind"] == "long" for x in f.findings)),
    ("**A wrong input stopped the program**, because nobody had thought of an empty text or a letter instead of a number.", lambda f: True),
    ("**Joining the work of several people** went wrong, and changes of one person disappeared.", lambda f: True),
)

NAMES = re.compile(r"\{([^}]+)\}")
# How two technologies meet, by their jobs.
MEETINGS = (
    (("the user interface", "the server"), "{the user interface} runs in the browser of the visitor, {the server} on a computer that you control. They only know each other through requests."),
    (("the user interface", "shared data in the browser"), "{shared data in the browser} keeps what several components need. {the user interface} draws the screen again when it changes."),
    (("the user interface", "the addresses of the pages"), "{the addresses of the pages} looks at the address and decides which component {the user interface} shows."),
    (("the user interface", "requests to servers"), "A component of {the user interface} can't reach the database. It uses {requests to servers} to ask the server."),
    (("the user interface", "data from servers"), "{data from servers} fetches the data and remembers it, so that {the user interface} doesn't ask twice for the same thing."),
    (("the server", "the database"), "{the server} receives a request, and asks {the database} for what it needs. The browser never talks to the database itself."),
    (("the website", "the database"), "{the website} has a part that runs on the server. Only this part may talk to {the database}."),
    (("the server", "logins"), "{the server} is asked who somebody is with every request. {logins} answer that, so that nobody has to send a password each time."),
    (("logins", "passwords"), "{passwords} is used once, at the login. After that, {logins} prove who it is."),
    (("the user interface", "the look"), "{the look} decides how a component looks, {the user interface} decides when it is there."),
    (("the database", "data that must be there quickly"), "{the database} keeps the truth. {data that must be there quickly} keeps copies that are needed often, and may lose them."),
    (("the server", "live updates"), "Normally {the server} only answers. With {live updates} it can also speak first, for example when a new message arrives."),
    (("the server", "checking input"), "{checking input} looks at what arrives, before {the server} works with it."),
)


# --- pieces for lessons that somebody wrote -------------------------------


def neighbours(facts: Facts, tool: dict, others: list[dict]) -> dict | None:
    """How a technology meets the others of this project."""
    purposes = {t["purpose"]: t["name"] for t in reversed(others)} | {tool["purpose"]: tool["name"]}
    found = [NAMES.sub(lambda m: purposes[m.group(1)], text) for wanted, text in MEETINGS if tool["purpose"] in wanted and all(w in purposes for w in wanted)]
    return block("list", "How it works together with the others", items=found) if found else None


def basic_in_project(facts: Facts, name: str) -> list[dict]:
    """What a fundamental idea looks like in this project."""
    title = "In your project"
    route = facts.busiest
    if name == "program":
        files, lines = facts.summary.get("files", 0), facts.summary.get("lines", 0)
        return [block("facts", title, "code", facts=[{"text": f"Your project is a program too. It has {_count(files, 'file')} and {lines:,} lines, written in {_list(facts.languages, 3)}.", "evidence": []},
                                                     *({"text": f"With `{c['run']}` you start this: `{c['does']}`.", "evidence": []} for c in (facts.guide.get("commands") or [])[:2])])]
    if name == "reading":
        for path in [f["path"] for f in facts.guide.get("first") or []] + [f["path"] for p in facts.guide.get("parts") or [] for f in p["files"]]:
            for one in (facts.file(path) or {}).get("symbols", []):
                lines = facts.explained(one["id"], 12) if one["kind"] in ("function", "method") and 3 < one["end"] - one["line"] < 22 else None
                if lines and 3 <= len(lines["lines"]) <= 10 and not lines["more"]:
                    return [block("lines", f"Read this with me: `{symbol(one['id'])}` from your project", "code", **lines, after="Cover the right side with your hand and explain each line yourself. Then compare.")]
        return []
    if name == "webapp":
        shown = [{"text": f"Your project has {_count(len(facts.screens), 'page')}. One of them is `{facts.screens[0]['address']}`, shown by `{symbol(facts.screens[0]['component'])}`.", "evidence": [place(facts.screens[0]["path"], facts.screens[0]["line"])]}] if facts.screens and facts.screens[0]["component"] else []
        shown += [{"text": f"Its server waits for {_count(facts.answered, 'request')}. One of them is `{facts.title(route)}`, to {facts.purpose(route)}.", "evidence": [place(route["path"], route["line"])]}] if route else []
        return [block("facts", title, "code", facts=shown)] if shown else []
    if name == "front-back":
        parts = facts.design.get("parts") or []
        return [block("facts", title, "code", facts=[{"text": f"**{p['name']}.** {p['text']}", "evidence": p["evidence"][:2]} for p in parts])] if parts else []
    if name == "api":
        if facts.routes:
            return [Pages(facts).requests(facts.routes, 8) | {"title": "The API of your own project"}]
        return [block("note", title, "code", text=["No requests of an own server were found in your project." + (" Your pages talk to the database service directly. That service has an API too, and your code uses it through a library." if facts.direct else "")])]
    if name == "json":
        for one in [r for r in [route, *facts.routes] if r and r.get("handler")]:
            lines = facts.explained(one["handler"], 60)
            hit = next((x for x in (lines or {}).get("lines", []) if "json" in x["code"].lower() or "Sends the answer" in x["text"]), None)
            if hit:
                return [block("facts", title, "code", facts=[{"text": f"Here `{symbol(one['handler'])}` answers `{facts.title(one)}`. The data leaves your server as JSON.", "evidence": [place(lines["path"], hit["line"], hit["code"])]}])]
        return []
    if name == "packages":
        return [block("facts", title, "code", facts=[{"text": f"**{t['name']}** is a package from other people. You use it for {t['purpose']}.", "evidence": t["evidence"][:1]} for t in facts.technologies[:6]])] if facts.technologies else []
    if name == "database" and facts.data:
        found = [{"text": f"Your project uses {facts.database}." if facts.database else "Your project works with a database.", "evidence": next((t["evidence"][:1] for t in facts.technologies if t["name"] == facts.database), [])}]
        found += [{"text": f"It keeps `{m['name']}`: read in {_count(m['read'] + m['query'], 'place')}, changed in {_count(m['write'] + m['delete'], 'place')}.", "evidence": []} for m in facts.models[:6]]
        return [block("facts", title, "code", facts=found)]
    return []
