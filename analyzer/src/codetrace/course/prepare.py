"""The questions of an interview about this project, in 16 categories, with answers that somebody can say out loud.

An answer is made of pieces. Each piece is proven by the code, written by the author, or true in general. Where only the author knows what to
say, there is a gap with a hint instead. Nothing is invented to make an answer sound better.
"""

from __future__ import annotations

import re
from functools import cached_property

from .build import Course, asked, slug
from .facts import OWN, Facts, _count, _list, singular, symbol
from .texts import IDEAS, TEXTS, TOOLS, folder, sections, split

CATEGORIES = (
    ("introduction", "Introduction and overview", "The first minute. It decides what they ask next."),
    ("problem", "Problem and goals", "Why the project exists, and for whom."),
    ("technology", "Choice of technologies", "Reasons, alternatives and prices."),
    ("architecture", "Architecture and system design", "The parts, and the way through them."),
    ("frontend", "Frontend", "What people see, and how it gets its data."),
    ("backend", "Backend", "How requests are received, checked and answered."),
    ("database", "Database and data", "What is kept, and how it belongs together."),
    ("features", "Single features", "Any feature can be picked. Know the main ones from click to answer."),
    ("api", "APIs and their connections", "How the parts talk to each other."),
    ("security", "Login and security", "Who may do what, and how you keep strangers out."),
    ("errors", "Errors and debugging", "What happens when it goes wrong, and how you find out why."),
    ("challenges", "Challenges", "Your own stories. Nobody can write them for you."),
    ("performance", "Speed and growth", "What gets slow, and what you would do then."),
    ("scenarios", "What if …?", "Small situations from real life, to think aloud."),
    ("limits", "Limits and next steps", "What is missing, and what you would do first."),
    ("advanced", "Deep questions", "For the end of a good interview."),
)
OF_GROUP = {"code": "backend", "screen": "frontend", "server": "backend", "data": "database", "safety": "security", "design": "performance", "work": "errors"}
OF_IDEA = {"rest": "api", "http": "api", "cors": "api", "realtime": "api", "parts": "architecture", "layers": "architecture", "services": "architecture", "errors": "errors", "failures": "scenarios",
           "watching": "errors", "components": "frontend", "complexity": "advanced", "transactions": "scenarios", "copies": "advanced", "numbers": "performance"}
LEVELS = {1: "beginner", 2: "intermediate", 3: "advanced"}
MOST_IDEAS = 3  # questions about ideas in one category
# Ideas that fit as a next step, the most useful first.
WORTH = {
    "validation": "It would be worth checking everything that the server receives in one place, before the real work begins.",
    "tests": "I would add a few tests for the most important way through the project, so that the next change doesn't break it unnoticed.",
    "pages": "Long lists could be loaded in pages, so that they stay quick when there is more data.",
    "indexes": "An index on the fields that are searched most would keep searching quick.",
    "limits": "A limit for how often somebody may send the same request would keep out people who try thousands of times.",
    "watching": "I would collect errors in one place, so that I notice them before somebody tells me.",
    "release": "Each change could be tested and put online by itself, so that no step is forgotten.",
    "cache": "What is read often and rarely changes could be kept ready in a cache.",
}
HOLE = re.compile(r"\{(\w+)\}")
SPOKEN = 130  # words a minute


def pairs(text: str) -> list[dict]:
    lines = [line for line in text.splitlines() if line.strip()]
    return [{"question": q[2:].strip(), "answer": a[2:].strip()} for q, a in zip(lines[::2], lines[1::2], strict=True)]


WRITTEN = [(name, settings, {k: v.strip("\n") for k, v in parts.items()}) for name, settings, parts in sections(folder("prepare.md"))]


class Preparation:
    def __init__(self, course: Course):
        self.course, self.facts = course, course.facts

    # --- what can be filled in -------------------------------------------

    @cached_property
    def known(self) -> dict[str, tuple[str, str, list[dict]]]:
        """Name of a gap: (text, basis, evidence). Names without a value are missing."""
        found = {name: value for name, value in self.values() if value and value[0]}
        for name in OWN:
            if self.facts.own(name):
                found[name] = (self.facts.own(name), "words", [])
        for name, (_, basis, _, *topic) in list(found.items()):
            if basis == "you" and self.facts.decided(topic[0])["reason"]:
                found[name] = (self.facts.decided(topic[0])["reason"], "words", [])
        return found

    def values(self):
        facts = self.facts
        yield "introduction", (facts.about["text"], "words", [{**{k: facts.about[k] for k in ("path", "line")}, "text": ""}]) if facts.about else None
        for name, kinds in (("problem", ("problem",)), ("users", ("users",)), ("goal", ("goal",)), ("hardest", ("challenges",)), ("next", ("future",))):
            section = next(iter(facts.written(*kinds)), None)
            yield name, (section[1]["text"][0], "words", [{"path": section[0]["path"], "line": section[1]["line"], "text": ""}]) if section else None
        names = [t["name"] for t in facts.technologies]
        chosen = next((t["name"] for t in facts.technologies if facts.decided(t["name"])["reason"]), "")
        if chosen:
            yield "choice", (f"I chose {chosen} for this reason: {facts.decided(chosen)['reason']}", "words", [])
        elif names:
            yield "choice", (f"Say here why you chose {names[0]}, and what it costs you.", "you", [], names[0])
        yield "features", (_list(self.can, 4), "code", []) if self.can else None
        yield "technologies", (_list(names, 5), "code", []) if names else None
        yield "main_feature", (f"the part about {facts.areas[0].name}", "code", []) if facts.areas and facts.areas[0].name else None
        yield "kept", ("What people enter is kept in one central place, so it is still there tomorrow, also on another device.", "general", []) if facts.database else None
        yield "languages", (f"It is written in {_list(facts.languages, 3)}.", "code", []) if facts.languages else None
        yield "stack_story", (self.stack(), "code", [])
        parts = facts.design.get("parts") or []
        if parts:
            yield "parts_story", (f"It has {_count(len(parts), 'main part')}. " + " ".join(f"{p['name']}: {p['text']}" for p in parts), "code", parts[0]["evidence"][:1])
            yield "parts_fail", (_named(next((p for p in parts if p["id"] == "server"), parts[0]), "fails"), "general", [])
        for part in parts:
            yield f"grows_{part['id']}", (_named(part, "grows"), "general", [])
        if facts.server and facts.screen:
            yield "rules_place", ("The rules stand on the server, because a visitor can change everything that runs in the browser.", "general", [])
        if facts.direct:
            yield "rules_place", ("The browser asks the database directly, so the rules about who may do what have to stand in the database itself, for each row.", "general", [])
        yield from self.screen()
        yield from self.server()
        yield from self.data()
        yield from self.trouble()

    @cached_property
    def can(self) -> list[str]:
        """What people can do, at most one thing from each feature at first."""
        facts = self.facts
        ranked = sorted(facts.routes, key=lambda r: -(2 * (r["method"] == "POST") + bool(r["senders"]) + bool(facts.changes(r))))
        seen: dict[str, str] = {}
        for area in facts.areas:
            best = next((r for r in ranked if r in area.routes and _spoken(facts.purpose(r))), None)
            if best:
                seen[facts.purpose(best)] = ""
        found = list(seen)[:4]
        if not found and facts.screens:
            found = [f"open {_count(len(facts.screens), 'page')}, such as {_list([f'`{s['address']}`' for s in facts.screens[:3]], 3)}"]
        return found

    def stack(self) -> str:
        facts = self.facts
        jobs = {t["purpose"]: t["name"] for t in reversed(facts.technologies)}
        found = []
        if facts.screen:
            found.append(f"What people see is made with {facts.screen}.")
        asks = jobs.get("requests to servers") or jobs.get("data from servers")
        if facts.server and facts.server != facts.screen:
            found.append(f"When they do something, the browser sends a request{f' with {asks}' if asks else ''} to the server, which is built with {facts.server}.")
        elif facts.server:
            found.append(f"{facts.server} also answers the requests, so the pages and the server are one project.")
        if facts.database:
            between = next((t["name"] for t in facts.used_for("the database") if t["name"] != facts.database), "")
            found.append(f"The data is kept in {facts.database}{f', and the code talks to it through {between}' if between else ''}.")
        named = {facts.screen, facts.server, facts.database, asks, *(t["name"] for t in facts.used_for("the database"))}
        rest = [f"{t['name']} for {t['purpose']}" for t in facts.technologies if t["name"] not in named]
        if rest:
            found.append(f"Besides, I use {_list(rest, 4)}.")
        return " ".join(found)

    def screen(self):
        facts = self.facts
        if facts.screens:
            most = next((p for p in facts.guide.get("parts") or [] if p["name"] == "Components"), None)
            yield "front", (f"There {'is' if len(facts.screens) == 1 else 'are'} {_count(len(facts.screens), 'page')}" + (f", and {_count(most['total'], 'file')} with components that the pages put together" if most else "") + ".", "code", [_at(facts.screens[0])])
            first = facts.screens[0]
            if first["component"]:
                shows = [f"`{symbol(x)}`" for x in first["shows"]]
                yield "start_page", (f"The address decides what is shown: `{first['address']}` leads to `{symbol(first['component'])}`" + (f", which uses {_list(shows, 3)}" if shows else "") + ".", "code", [_at(first)])
            sending = [s for s in facts.screens if s["sends"]]
            if sending:
                titles = {r["id"]: facts.title(r) for r in facts.routes}
                sent = [f"`{titles[i]}`" for i in sending[0]["sends"] if i in titles]
                if sent:
                    yield "front_requests", (f"For example, the page `{sending[0]['address']}` sends {_list(sent, 3)}.", "code", [_at(sending[0])])
            elif any(s["reads"] for s in facts.screens):
                reading = next(s for s in facts.screens if s["reads"])
                yield "front_requests", (f"For example, the page `{reading['address']}` reads {_list([f'`{x}`' for x in reading['reads']], 3)} from the database.", "code", [_at(reading)])
        yield "shared", self.learned("shared-state")
        yield "waiting", self.learned("waiting") or ("Say here what your pages show while they wait, when nothing was found, and when it failed. Try it out with a slow connection.", "you", [], "What people see while they wait")

    def learned(self, name: str) -> tuple | None:
        idea = self.facts.learned.get(name)
        return (" ".join(idea["text"]), "code", idea["evidence"][:2]) if idea and idea["state"] == "found" else None

    def server(self):
        facts = self.facts
        if not facts.routes:
            if facts.direct or facts.data:
                yield "input", self.learned("validation")
            return
        story = facts.story.get("server")
        yield "back", (f"The server answers {_count(facts.answered, 'request')}" + (f" with {facts.server}" if facts.server else "") + ".", "code", [_at(facts.routes[0])])
        yield "api", (f"My server offers {_count(facts.answered, 'request')}, and the browser uses them to load and change data.", "code", [_at(facts.routes[0])])
        yield "groups", (next((t for t in (story or {}).get("text", []) if t.startswith("Grouped")), ""), "code", [])
        one = facts.busiest
        yield "way", (" ".join(facts.told(one)), "code", [_at(one)])
        other = next((r for a in facts.areas if one not in a.routes for r in sorted(a.routes, key=lambda r: -len(facts.changes(r))) if facts.handler(r)), None)
        if other:
            yield "second", (" ".join(facts.told(other)), "code", [_at(other)])
        group = next((a for a in facts.areas if len({r["method"] for r in a.routes}) > 1), None)
        if group:
            by = {r["method"]: r for r in reversed(group.routes)}
            yield "api_example", ("For example: " + "; ".join(f"`{facts.title(r)}` is there to {facts.purpose(r)}" for r in by.values()) + ".", "code", [_at(next(iter(by.values())))])
        if facts.guards:
            guarded = sum(bool(r["guards"]) for r in facts.routes)
            names = [f"`{name}` ({count})" for name, count in facts.guards.most_common(4)]
            first = next(r for r in facts.routes if r["guards"])
            yield "guards", (f"For {guarded} of {_count(len(facts.routes), 'request')}, functions run before the real work: {_list(names, 4)}.", "code", [_at(first)])
            loose = [r for r in facts.changing if not r["guards"]]
            if loose:
                yield "open_requests", (f"{capital(_count(len(loose), 'request'))} that can change something {'has' if len(loose) == 1 else 'have'} no such check in front, such as `{facts.title(loose[0])}`.", "code", [_at(loose[0])])
        elif facts.changing:
            yield "open_requests", (f"Say here who may use `{facts.title(facts.changing[0])}`, and which line checks it. CodeTrace found no check that runs before it, so look inside the function.", "you", [_at(facts.changing[0])], "Who may change something")
        yield "input", self.learned("validation") or ("Say here how your server checks what it receives. CodeTrace found no library for it, so either you check by hand, or nothing is checked. Both can be said openly.", "you", [], "How input is checked")

    def data(self):
        facts = self.facts
        if facts.things:
            yield "things", (f"My project keeps {_list([f'`{t}`' for t in facts.things], 6)}.", "code", [])
            most = max(facts.models, key=lambda m: m["write"] + m["delete"])
            if most["write"] + most["delete"]:
                yield "writes", (f"`{most['name']}` is changed in the most places: {most['write'] + most['delete']}.", "code", [])
        if facts.database:
            yield "database", (f"The data is kept in {facts.database}.", "code", next((t["evidence"][:1] for t in facts.technologies if t["name"] == facts.database), []))
            own, more = facts.decided(facts.database), TOOLS.get(facts.database)
            if own["reason"]:
                yield "database_reason", (own["reason"], "words", [])
            if own["drawback"] or more:
                yield "database_cost", (own["drawback"], "words", []) if own["drawback"] else (f"The price is this: {more['cost']}", "general", [])

    def trouble(self):
        facts = self.facts
        login = facts.used_for("logins")
        if login or facts.found("login"):
            yield "login", self.learned("login") or (f"For logins, my project uses {_list([t['name'] for t in login], 2)}.", "code", login[0]["evidence"][:1])
        yield "passwords", self.learned("passwords")
        if facts.settings:
            yield "secrets", (f"My project reads {_count(len(facts.settings), 'setting')} from outside: {_list([f'`{s['name']}`' for s in facts.settings], 5)}.", "code", facts.settings[0]["places"][:1])
        refused = next(((r, x) for r in sorted(facts.routes, key=lambda r: -len(r["data"])) for x in facts.refusals(r)), None)
        if refused:
            route, x = refused
            yield "refusal", (f"For example, in `{facts.title(route)}` there is a check that stops the work. {x['says'] if x['when'] else f"It {_lower(x['says'])}"}", "code", [{"path": x["path"], "line": x["line"], "text": x["text"]}])
        tight = (facts.design.get("tight") or [None])[0]
        if tight:
            yield "tight", (tight["text"], "code", tight["evidence"][:1])
            yield "tight_better", (tight["better"], "better", [])
            yield "limit", (tight["text"], "code", tight["evidence"][:1])
            yield "limit_sentence", (f"One thing isn't solved yet: {tight['text']}", "code", tight["evidence"][:1])
        written = next(iter(facts.written("limits")), None)
        if written:
            yield "limit", (written[1]["text"][0], "words", [{"path": written[0]["path"], "line": written[1]["line"], "text": ""}])
        elif not tight and facts.findings:
            yield "limit", (facts.findings[0]["text"], "code", facts.findings[0]["evidence"][:1])
        waiting = next((i for i in WORTH if facts.learned.get(i, {}).get("state") == "next"), None)
        if waiting:
            yield "next_idea", (WORTH[waiting], "better", [])
        tests = facts.summary.get("tests", 0)
        yield "tests", (f"My project has {_count(tests, 'file')} with tests.", "code", []) if tests else ("At the moment, my project has no tests that CodeTrace could find. I only notice a mistake when I try it out, and that is its weakest point.", "code", [])
        changing = next((r for r in facts.changing if facts.reads(r) and set(facts.reads(r)) & set(facts.changes(r))), None)
        if changing:
            yield "race", (f"In my project I would look at `{facts.title(changing)}` first, because it reads and changes {_list([f'`{t}`' for t in set(facts.reads(changing)) & set(facts.changes(changing))], 2)}.", "code", [_at(changing)])

    # --- one answer ------------------------------------------------------

    def answer(self, lines: str) -> list[dict]:
        """Sentences whose facts are missing are left out. Where only the author knows what to say, a gap stands instead."""
        found = []
        for line in filter(None, map(str.strip, lines.splitlines())):
            holes = HOLE.findall(line)
            if all(h in self.known for h in holes):
                values = [self.known[h] for h in holes]
                alone = len(holes) == 1 and line == f"{{{holes[0]}}}"
                basis = "general" if not values else values[0][1] if len({v[1] for v in values}) == 1 else "code"
                if alone and basis == "you":
                    found.append({"text": values[0][0], "basis": "you", "topic": values[0][3], "evidence": values[0][2]})
                    continue
                found.append({"text": HOLE.sub(lambda m: self.known[m.group(1)][0], line), "basis": basis, "evidence": [e for v in values for e in v[2]][:2]})
            elif gap := next((h for h in holes if h in OWN and h not in self.known), ""):
                topic, hint = OWN[gap]
                found.append({"text": hint, "basis": "you", "topic": topic, "evidence": []})
            elif holes == ["database_reason"] and self.facts.database:
                found.append({"text": f"Say here why you chose {self.facts.database}. “I knew it already” is a fair reason.", "basis": "you", "topic": self.facts.database, "evidence": []})
        return found

    def allowed(self, category: str, settings: dict) -> bool:
        facts = self.facts
        needed = {"frontend": facts.screens or facts.screen, "backend": facts.routes, "database": facts.data, "api": facts.routes, "features": facts.areas, "technology": facts.technologies,
                  "architecture": facts.design.get("parts")}
        rule = {"login": facts.used_for("logins") or facts.found("login"), "changing": facts.changing or any(s["changes"] for s in facts.screens), "server": facts.routes, "settings": facts.settings, "access": facts.routes or facts.direct, "": True}[settings.get("when", "")]
        return bool(needed.get(category, True)) and bool(rule)

    # --- all questions ---------------------------------------------------

    @cached_property
    def questions(self) -> dict[str, dict]:
        found = [*self.written(), *self.decisions(), *self.features(), *self.ideas()]
        order = {name: n for n, (name, *_) in enumerate(CATEGORIES)}
        return {q["id"]: q for q in sorted(found, key=lambda q: (order[q["category"]], q["level"]))}

    def question(self, id: str, category: str, level: int, prompt: str, *, asks: list[str], concepts: list[str], explain: list[str], answer: list[dict], follow: list[dict], mistakes: list[str], facts: list[dict] = ()) -> dict:
        known = [self.course.lessons[i] for i in map(self.course.id_of, concepts) if i in self.course.lessons]
        words = sum(len(a["text"].split()) for a in answer if a["basis"] != "you")
        return {"id": id, "category": category, "level": level, "prompt": prompt, "asks": asks, "concepts": [{"id": x.id, "title": x.title, "text": x.gist} for x in known],
                "explain": explain, "facts": list(facts), "answer": answer, "seconds": round(words / SPOKEN * 60 / 5) * 5, "gaps": sum(a["basis"] == "you" for a in answer), "follow": follow, "mistakes": mistakes}

    def written(self):
        for name, settings, parts in WRITTEN:
            if self.allowed(settings["category"], settings):
                answer = self.answer(parts["answer"])
                if answer:
                    yield self.question(name, settings["category"], int(settings["level"]), settings["prompt"], asks=_paragraphs(parts["asks"]), concepts=split(settings.get("concepts", "")),
                                        explain=_paragraphs(parts["explain"]), answer=answer, follow=pairs(parts["follow"]), mistakes=parts["mistakes"].splitlines())

    def decisions(self):
        """Why this technology? The reason belongs to the author. What others say is shown as what others say."""
        facts = self.facts
        for number, tool in enumerate(facts.technologies[:6]):
            name, more, own = tool["name"], TOOLS.get(tool["name"]), facts.decided(tool["name"])
            if not more:
                continue
            answer = [{"text": f"I use {name} for {tool['purpose']}.", "basis": "code", "evidence": tool["evidence"][:1]}]
            answer.append({"text": own["reason"], "basis": "words", "evidence": []} if own["reason"] else
                          {"text": f"Say here why you chose it. Many people give this reason, take it only if it was yours too: {more['why']}", "basis": "you", "topic": name, "evidence": []})
            answer.append({"text": own["option"], "basis": "words", "evidence": []} if own["option"] else {"text": f"I could also have used something else, for example {_either(more['instead'])}.", "basis": "general", "evidence": []})
            answer.append({"text": own["drawback"], "basis": "words", "evidence": []} if own["drawback"] else {"text": f"The price is this: {more['cost']}", "basis": "general", "evidence": []})
            text = TEXTS.get(name)
            follow = [{"question": prompt, "answer": " ".join(point for point, _ in points)} for prompt, *points in more["ask"][:3]]
            yield self.question(f"why-{slug(name)}", "technology", 2 if number < 3 else 3, f"Why did you use {name}?",
                                asks=[f"Not whether {name} is good, but whether you chose it. They want a reason, an alternative and a price."], concepts=[name], explain=[more["what"], *(text.parts.get("simpler", []) if text else []), f"Which problem does it solve? {more['why']}"],
                                answer=answer, follow=follow, mistakes=[f"“{name} is the best.” Best at what, and compared with what?", "Giving a reason that you can't explain when they ask further."],
                                facts=[{"text": f"It is used in {_count(tool['files'], 'file')}.", "evidence": tool["evidence"]}])

    def features(self):
        """Any feature can be picked, so each large one gets a question of its own."""
        facts = self.facts
        for number, area in enumerate([a for a in facts.areas if a.name][:6]):
            lesson = next((x.id for x in self.course.lessons.values() if x.chapter == "features" and x.id.startswith(f"feature-{facts.areas.index(area)}-")), "")
            ranked = sorted((r for r in area.routes if r.get("handler")), key=lambda r: -(3 * bool(facts.changes(r)) + 2 * bool(r["guards"]) + (r["method"] == "POST")))
            able = [p for p in dict.fromkeys(facts.purpose(r) for r in area.routes) if _spoken(p)]
            shown = ranked[0] if ranked else None
            answer = [{"text": f"With this feature, people can {_list(able, 4)}.", "basis": "code", "evidence": [_at(area.routes[0])]}] if able else []
            if shown:
                answer += [{"text": " ".join(facts.told(shown)), "basis": "code", "evidence": [_at(shown)]}]
                refused = facts.refusals(shown)
                answer.append({"text": refused[0]["says"] if refused[0]["when"] else f"If something is wrong, it {_lower(refused[0]['says'])}", "basis": "code", "evidence": [{"path": refused[0]["path"], "line": refused[0]["line"], "text": refused[0]["text"]}]} if refused
                              else {"text": "Say here what a visitor sees when it fails. Try it out first, because CodeTrace found no line for it.", "basis": "you", "topic": f"Errors in {area.name}", "evidence": []})
            else:
                for screen in area.screens[:2]:
                    does = ([f"reads {_list([f'`{x}`' for x in screen['reads']], 3)}"] if screen["reads"] else []) + ([f"changes {_list([f'`{x}`' for x in screen['changes']], 3)}"] if screen["changes"] else [])
                    answer.append({"text": f"The page `{screen['address']}` is made by `{symbol(screen['component'])}`" + (f", and it {' and '.join(does)}" if does else "") + ".", "basis": "code", "evidence": [_at(screen)]})
                answer.append({"text": "Add in one sentence what a person wants to do there.", "basis": "you", "topic": f"The feature {area.name}", "evidence": []})
            changed = list(dict.fromkeys(t for r in area.routes for t in facts.changes(r)))
            follow = [{"question": "What happens if somebody sends the same request twice?", "answer": "Loading twice does no harm. Adding twice can create two entries. So the button should be switched off while it waits, and the server should be able to notice a repetition."}]
            if changed:
                follow.append({"question": "What changes in the data, and what if the server stops in the middle?", "answer": f"{_list([f'`{t}`' for t in changed], 3)} can change. If several changes belong together, they need a transaction, so that either all of them happen or none."})
            guards = list(dict.fromkeys(symbol(g) for r in area.routes for g in r["guards"]))
            follow.append({"question": "Who may use this feature?", "answer": f"Before the work, {_list([f'`{g}`' for g in guards], 3)} run{'s' if len(guards) == 1 else ''}. I can say what each one checks." if guards else
                           "CodeTrace found no check in front of it. Look whether the function checks it itself. If not, everybody may use it, and you should be able to say whether that is intended."})
            yield self.question(f"feature-{slug(area.name)}", "features", 2 if number < 3 else 3, f"How does the feature “{area.name}” work?",
                                asks=["They pick a feature and go deep. They want to hear what a person can do with it, which code runs, and what happens when it fails."], concepts=[lesson] if lesson else [],
                                explain=["Begin with the person: what do they want to do here? Then go one way from the click to the answer, and name the function that does the work. At the end, say what happens when something is wrong.",
                                         "You don't have to mention every request. One that you know completely is better than five that you only know by name."],
                                answer=answer, follow=follow, mistakes=["Beginning with the code, before it is clear what the feature is for.", "“Then it is saved.” Where, by which function, and what if that fails?"])

    def ideas(self):
        """The ideas behind the project. At first those that are really in the code."""
        facts, count = self.facts, {}
        for idea in sorted((IDEAS[i] | facts.learned[i] for i in IDEAS if i in facts.learned), key=lambda i: i["state"] != "found"):
            category = OF_IDEA.get(idea["id"]) or OF_GROUP[idea["group"]]
            if count.get(category, 0) >= (MOST_IDEAS if category != "performance" else 4) or not self.allowed(category, {}):
                continue
            for number, (prompt, *points) in enumerate(idea["ask"][:1]):
                count[category] = count.get(category, 0) + 1
                level = 3 if category in ("advanced", "performance", "scenarios") or idea["state"] == "next" else 2
                text = TEXTS[idea["id"]]
                taught = facts.learned[idea["id"]]
                yield self.question(f"idea-{idea['id']}-{number}", category, level, prompt,
                                    asks=["Do you know the idea behind your code, and not only the line that uses it?" if idea["state"] == "found" else "This isn't in your code, as far as CodeTrace can see. They ask it anyway, to see whether you have thought about it."],
                                    concepts=[idea["id"]], explain=[IDEAS[idea["id"]]["gist"], *text.parts["simpler"]], facts=[{"text": " ".join(taught["text"]), "evidence": taught["evidence"]}],
                                    answer=[{"text": point, "basis": "general", "evidence": []} for point, _ in points], follow=[{"question": hint, "answer": point} for point, hint in points if hint.endswith("?")],
                                    mistakes=IDEAS[idea["id"]]["mistakes"][:2])

    def outline(self) -> list[dict]:
        """The categories that this project has questions for."""
        found = []
        for name, title, gist in CATEGORIES:
            mine = [q for q in self.questions.values() if q["category"] == name]
            if mine:
                found.append({"id": name, "title": title, "gist": gist, "questions": [{"id": q["id"], "level": q["level"], "prompt": q["prompt"], "gaps": q["gaps"]} for q in mine]})
        return found


def capital(text: str) -> str:
    return text[:1].upper() + text[1:]


def _lower(text: str) -> str:
    """Several sentences about one refusal, as one that can be spoken."""
    parts = [p.strip().rstrip(".") for p in re.split(r"(?<=[.`)]) (?=[A-Z])|\. (?=[A-Z])", text) if p.strip()]
    return _list([p[:1].lower() + p[1:] for p in parts], 3) + "."


def _either(names: str) -> str:
    found = [n.strip().removeprefix("or ") for n in names.split(", ")][:3]
    return found[0] if len(found) == 1 else f"{', '.join(found[:-1])} or {found[-1]}"


def _named(part: dict, what: str) -> str:
    """The sentences about a part begin with "It", which says nothing outside its box."""
    name, text = re.sub(r" \(.*", "", part["name"]), part[what]
    text = re.sub(r"\b(If|When) it\b", lambda m: f"{m.group(1)} {name[:1].lower()}{name[1:]}", text, count=1)
    return re.sub(r"^It\b", name, text) if text.startswith("It ") or name[4:] in text[:40] else f"{name}: {text}"


def _at(item: dict) -> dict:
    return {"path": item["path"], "line": item["line"], "text": ""}


def _paragraphs(text: str) -> list[str]:
    return [" ".join(p.split()) for p in text.split("\n\n") if p.strip()]


def _spoken(purpose: str) -> bool:
    """`load “config” (paypal)` is right, but nobody would say it about what people can do."""
    return "“" not in purpose and "server" not in purpose


__all__ = ["CATEGORIES", "LEVELS", "SPOKEN", "Facts", "Preparation", "asked", "singular"]
