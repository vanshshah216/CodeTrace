"""Find backend routes and frontend HTTP calls, then connect them."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .facts import Arg, Call, FileFacts, Parts
from .model import EXACT, LIKELY, Edge, HttpCall, Route
from .resolve import Resolver, Target
from .urls import LOCAL_HOST, PARAM, flatten, join, matches, segments, split_host

HTTP_METHODS = {"get", "post", "put", "patch", "delete", "head", "options"}
PYTHON_APPS = {"FastAPI": "fastapi", "APIRouter": "fastapi", "Flask": "flask", "Blueprint": "flask"}
JS_APPS = {"express": True, "fastify": True, "Fastify": True, "Hono": True, "Router": False, "express.Router": False,
           "require().Router": False, "require:express": True, "require:fastify": True}
ROOTS = {"FastAPI", "Flask"}  # an app needs no prefix; a router's prefix is unknown until it is mounted
SPRING_MAPPINGS = {f"{m.title()}Mapping": m.upper() for m in ("get", "post", "put", "patch", "delete")}
NO_ROUTE = "no matching route in this project"
PATH_NAME = re.compile(r"(path|url|uri|endpoint|route|resource)$", re.IGNORECASE)

Key = tuple[str, str]  # (scope id, variable name)


@dataclass
class _Mount:
    parent: Key
    prefix: str
    known: bool
    path: str
    line: int
    guards: list[str] = field(default_factory=list)
    gaps: list[str] = field(default_factory=list)


@dataclass
class _Place:
    """One way to reach a router from the app."""

    prefix: str = ""
    known: bool = False
    guards: list[str] = field(default_factory=list)
    gaps: list[str] = field(default_factory=list)
    mounts: list[tuple[str, int, str]] = field(default_factory=list)


@dataclass
class _Router:
    key: Key
    framework: str
    prefix: str = ""
    known: bool = True
    is_app: bool = False
    mounts: list[_Mount] = field(default_factory=list)
    middleware: list[tuple[int, str]] = field(default_factory=list)
    gaps: list[tuple[int, str]] = field(default_factory=list)


class Web:
    def __init__(self, resolver: Resolver):
        self.r = resolver
        self.routes: list[Route] = []
        self.http_calls: list[HttpCall] = []
        self.edges: list[Edge] = []
        self.routers: dict[Key, _Router] = {}

    def run(self) -> None:
        for facts in self.r.files.values():
            self.find_routers(facts)
        for _ in range(3):  # an app can be passed on more than once
            for facts in self.r.files.values():
                self.follow_arguments(facts)
        for facts in self.r.files.values():
            self.find_mounts(facts)
        for facts in self.r.files.values():
            if facts.language == "python":
                self.python_hooks(facts)
        for facts in self.r.files.values():
            if facts.language == "python":
                self.python_routes(facts)
            elif facts.language == "java":
                self.spring_routes(facts)
            else:
                self.express_routes(facts)
                self.next_routes(facts)
        self.find_http_calls()
        self.connect()

    # --- routers and their prefixes -------------------------------------

    def text_of(self, facts: FileFacts, scope: str, argument: Arg | None) -> tuple[str, bool]:
        """(string value, whether it is fully known)."""
        if argument is None:
            return "", True
        parts: Parts | None = argument.parts or ([("v", argument.name)] if argument.name else None)
        if parts is None:
            return "", False
        url, unknown = flatten(self.r, facts.path, scope, parts)
        return url, not unknown

    def find_routers(self, facts: FileFacts) -> None:
        for key, call in facts.inits.items():
            if facts.language == "python" and call.name in PYTHON_APPS:
                prefix, known = self.text_of(facts, key[0], call.kwargs.get("prefix") or call.kwargs.get("url_prefix"))
                router = _Router(key, PYTHON_APPS[call.name], prefix, known, call.name in ROOTS)
                router.middleware += [(0, t) for t in self.dependencies(call)]
                self.routers[key] = router
            elif facts.language in ("javascript", "typescript") and call.text in JS_APPS:
                self.routers[key] = _Router(key, "express", is_app=JS_APPS[call.text])

        for key, declared in facts.types.items():  # def setup(app: FastAPI)
            if facts.language == "python" and declared in ROOTS and key not in facts.inits:
                self.routers.setdefault(key, _Router(key, PYTHON_APPS[declared], is_app=True))

    def follow_arguments(self, facts: FileFacts) -> None:
        """`addRoutes(app)`: inside that function, its parameter is the same app."""
        for call in facts.calls:
            if call.kind != "calls" or not call.args and not call.kwargs:
                continue
            given = [(i, a) for i, a in enumerate(call.args)] + list(call.kwargs.items())
            passed = [(at, r) for at, a in given if a.name and (r := self.router_for(facts, call.caller, a.name))]
            target = self.r.callable(self.r.resolve(call)) if passed else None
            if not target or target.kind != "symbol":
                continue
            names = self.r.files[self.r.symbols[target.value].path].params.get(target.value, [])
            for at, router in passed:
                name = at if at in names else names[at] if isinstance(at, int) and at < len(names) else None
                if name and (target.value, name) not in self.routers:
                    key = (target.value, name)
                    self.routers[key] = _Router(key, router.framework, 
                                                mounts=[_Mount(router.key, "", True, facts.path, call.line)])

    def router_for(self, facts: FileFacts, scope: str, dotted: str) -> _Router | None:
        if "." not in dotted:
            at: str | None = scope
            while at:
                if (at, dotted) in self.routers:
                    return self.routers[(at, dotted)]
                at = self.r.symbols[at].parent if at in self.r.symbols else None
            if (facts.module_id, dotted) in self.routers:
                return self.routers[(facts.module_id, dotted)]
        return self.router_at(self.r.resolve_name(facts.path, scope, dotted))

    def router_at(self, target: Target | None) -> _Router | None:
        if target and target.kind == "module" and self.r.files[target.value].language != "python":
            target = self.r.exported(target.value, "default")
        if target and target.kind == "symbol":
            symbol = self.r.symbols[target.value]
            return self.routers.get((symbol.parent or f"{symbol.path}::", symbol.name))
        return None

    def required_router(self, facts: FileFacts, call: Call | None) -> _Router | None:
        if call and call.name == "require" and call.args and call.args[0].parts:
            path = self.r.find_js(facts.path, call.args[0].parts[0][1])
            return self.router_at(Target("module", path)) if path else None
        return None

    def find_mounts(self, facts: FileFacts) -> None:
        for call in facts.calls:
            if not call.receiver:
                continue
            if facts.language == "python" and call.name in ("include_router", "register_blueprint"):
                parent = self.router_for(facts, call.caller, ".".join(call.receiver))
                child = self.router_for(facts, call.caller, call.args[0].name) if call.args and call.args[0].name else None
                if parent and child:
                    given = call.kwargs.get("prefix") or call.kwargs.get("url_prefix")
                    if given and call.name == "register_blueprint":
                        child.prefix = ""  # url_prefix given at registration replaces the blueprint's own
                    prefix, known = self.text_of(facts, call.caller, given)
                    child.mounts.append(_Mount(parent.key, prefix, known, facts.path, call.line, self.dependencies(call)))
            elif facts.language in ("javascript", "typescript") and call.name == "use":
                parent = self.router_for(facts, call.caller, ".".join(call.receiver))
                if parent is None:
                    continue
                for arguments in self.unroll(facts, call):
                    self.mount(facts, call, parent, arguments)

    def unroll(self, facts: FileFacts, call: Call) -> list[list[Arg]]:
        """`routes.forEach((r) => app.use(r.path, r.route))` is one mount per list item."""
        for scope, item, source, start, end in reversed(facts.loops):
            if scope != call.caller or not start <= call.line <= end:
                continue
            if not any((a.name or "").startswith(item + ".") for a in call.args):
                continue
            entries = facts.lists.get((scope, source)) or facts.lists.get((facts.module_id, source)) or []
            return [
                [(e.fields or {}).get(a.name.split(".")[1], Arg()) if (a.name or "").startswith(item + ".") else a
                 for a in call.args]
                for e in entries
            ]
        return [call.args]

    def mount(self, facts: FileFacts, call: Call, parent: _Router, rest: list[Arg]) -> None:
        prefix, known = "", True
        first = rest[0] if len(rest) > 1 and not rest[0].is_function else Arg()
        if first.parts is not None or (first.name and self.r.constant(facts.path, call.caller, first.name)):
            (prefix, known), rest = self.text_of(facts, call.caller, first), rest[1:]
        guards: list[str] = []
        gaps: list[str] = []
        mounted = False
        for argument in _flat(rest):
            child = (
                self.router_for(facts, call.caller, argument.name)
                if argument.name and not argument.is_function
                else self.required_router(facts, argument.call)
            )
            if child:
                child.mounts.append(_Mount(parent.key, prefix, known, facts.path, call.line, list(guards), list(gaps)))
                mounted = True
            elif target := self.function_for(facts, call.caller, argument):
                guards.append(target)
            elif gap := self.gap(facts, call.caller, argument):
                gaps.append(gap)
        if not mounted and prefix:  # runs only for some paths, which isn't worked out here
            parent.gaps += [(call.line, self.r.symbols[g].name) for g in guards] + [(call.line, g) for g in gaps]
        elif not mounted:
            parent.middleware += [(call.line, g) for g in guards]
            parent.gaps += [(call.line, g) for g in gaps]

    def gap(self, facts: FileFacts, scope: str, argument: Arg) -> str | None:
        """What to call an argument that might be the project's own code, or None if it comes from a library."""
        if argument.is_function:
            return "an inline function"
        if argument.name:
            target, shown = self.r.resolve_name(facts.path, scope, argument.name), argument.name
        elif argument.call:
            target, shown = self.r.resolve(argument.call), argument.call.text
        else:
            return "an expression"
        return None if target and target.kind == "external" else shown

    def python_hooks(self, facts: FileFacts) -> None:
        """Functions that Flask or FastAPI runs before every handler."""
        for decorator in facts.decorators:
            call = decorator.call
            router = self.router_for(facts, call.caller, ".".join(call.receiver)) if call.receiver else None
            if router and call.name == "before_app_request":
                for other in self.routers.values():
                    if other.is_app:
                        other.middleware.append((0, decorator.target))
            elif router and call.name in ("before_request", "middleware"):
                router.middleware.append((0, decorator.target))
        for call in facts.calls:
            if call.name == "add_middleware" and call.receiver and call.args:
                router = self.router_for(facts, call.caller, ".".join(call.receiver))
                if router and (target := self.function_for(facts, call.caller, call.args[0])):
                    router.middleware.append((0, target))
                elif router and (gap := self.gap(facts, call.caller, call.args[0])):
                    router.gaps.append((0, gap))

    def function_for(self, facts: FileFacts, scope: str, argument: Arg) -> str | None:
        """The project function an argument refers to: `auth`, `auth("admin")`, `wrap(save)`."""
        if argument.is_function:
            return argument.name
        if argument.name:
            target = self.r.resolve_name(facts.path, scope, argument.name)
            return target.value if target and target.kind == "symbol" else None
        if argument.call:
            for inner in argument.call.args:
                found = self.function_for(facts, scope, inner) if inner.name else None
                if found and self.r.symbols[found].kind in ("function", "method"):
                    return found
            target = self.r.resolve(argument.call)
            return target.value if target and target.kind == "symbol" else None
        return None

    def dependencies(self, call: Call) -> list[str]:
        """FastAPI `dependencies=[Depends(x)]`."""
        given = call.kwargs.get("dependencies")
        found = []
        for item in (given.items or []) if given else []:
            if item.call and item.call.name in ("Depends", "Security") and item.call.args and item.call.args[0].name:
                target = self.r.resolve_name(call.caller.split("::")[0], call.caller, item.call.args[0].name)
                if target and target.kind == "symbol":
                    found.append(target.value)
        return found

    def placements(self, router: _Router, line: int, seen: tuple[Key, ...] = ()) -> list[_Place]:
        """Every way a router can be reached, with what runs on the way."""
        guards = [target for at, target in router.middleware if at < line]
        gaps = [text for at, text in router.gaps if at < line]
        if router.key in seen:
            return []
        if not router.mounts:
            return [_Place(router.prefix, router.known and router.is_app, guards, gaps)]
        result = []
        for mount in router.mounts:
            for above in self.placements(self.routers[mount.parent], mount.line, (*seen, router.key)):
                result.append(_Place(
                    join(above.prefix, mount.prefix, router.prefix),
                    above.known and mount.known and router.known,
                    above.guards + mount.guards + guards,
                    above.gaps + mount.gaps + gaps,
                    [*above.mounts, (mount.path, mount.line, mount.prefix)],
                ))
        return result

    def add_route(self, method: str, own: str, handler: str | None, path: str, line: int, framework: str,
                  known: bool = True, place: _Place | None = None, guards: list[str] | None = None,
                  gaps: list[str] | None = None, router: _Router | None = None) -> None:
        place = place or _Place(known=True)
        pattern = join(place.prefix, own)
        route_id = f"route::{method} {pattern}"
        if any(r.id == route_id for r in self.routes):
            route_id += f" @{path}:{line}"
        self.routes.append(Route(
            route_id, method, pattern, handler, path, line, framework, EXACT if known and place.known else LIKELY,
            own, "|".join(router.key) if router else "", place.mounts, place.gaps + (gaps or []),
        ))
        if handler:
            self.edges.append(Edge(route_id, handler, "handles", path, line, EXACT, f"{framework} route"))
        for guard in dict.fromkeys(place.guards + (guards or [])):
            self.edges.append(Edge(route_id, guard, "middleware", path, line, EXACT, f"{framework} middleware"))

    # --- frameworks -----------------------------------------------------

    def python_routes(self, facts: FileFacts) -> None:
        checks: dict[str, list[str]] = {}  # @permission_required and the like, defined in this project
        gaps: dict[str, list[str]] = {}
        for decorator in facts.decorators:
            found = self.r.resolve(decorator.call)
            if found and found.kind == "symbol" and self.r.symbols[found.value].kind in ("function", "class"):
                checks.setdefault(decorator.target, []).append(found.value)
            elif not found or found.kind != "external":
                is_route = decorator.call.name in HTTP_METHODS | {"route", "api_route"}
                if not is_route or not self.router_for(facts, decorator.call.caller, ".".join(decorator.call.receiver)):
                    gaps.setdefault(decorator.target, []).append(decorator.call.text)
        for decorator in facts.decorators:
            call = decorator.call
            if call.name in HTTP_METHODS:
                methods = [call.name.upper()]
            elif call.name in ("route", "api_route"):
                listed = call.kwargs.get("methods")
                methods = [i.parts[0][1].upper() for i in (listed.items or []) if i.parts] if listed else ["GET"]
                methods = methods or ["ANY"]  # listed in a way we can't read: keep the route
            else:
                continue
            path = call.args[0] if call.args else call.kwargs.get("path") or call.kwargs.get("rule")
            if not call.receiver or path is None:
                continue
            router = self.router_for(facts, call.caller, ".".join(call.receiver))
            if router is None:
                continue
            own, known = self.text_of(facts, call.caller, path)
            guards = self.dependencies(call) + checks.get(decorator.target, [])
            for place in self.placements(router, call.line):
                for method in methods:
                    self.add_route(method, own, decorator.target, facts.path, call.line, router.framework, known, place,
                                   guards, gaps.get(decorator.target), router)

    def express_routes(self, facts: FileFacts) -> None:
        for call in facts.calls:
            if call.name not in HTTP_METHODS | {"all"} or not call.receiver:
                continue
            chained = call.kwargs.get("route path")
            path, handlers = (chained, call.args) if chained else (call.args[0] if call.args else None, call.args[1:])
            if path is None or path.parts is None or not handlers:
                continue
            router = self.router_for(facts, call.caller, call.receiver[0])
            if router is None:
                # `module.exports = (app) => app.get(...)`: the app is a parameter, so its prefix is unknown
                if call.receiver[0] not in ("app", "router", "server") or not path.parts[0][1].startswith("/"):
                    continue
                placements = [_Place(gaps=["the app it is attached to"])]
            else:
                placements = self.placements(router, call.line)
            handlers = _flat(handlers)
            functions = [self.function_for(facts, call.caller, h) for h in handlers]
            gaps = [self.gap(facts, call.caller, h) for h, f in zip(handlers[:-1], functions, strict=False) if not f]
            own, known = self.text_of(facts, call.caller, path)
            method = "ANY" if call.name == "all" else call.name.upper()
            for place in placements:
                self.add_route(method, own, functions[-1], facts.path, call.line, "express", known, place,
                               [f for f in functions[:-1] if f], [g for g in gaps if g], router)

    def next_routes(self, facts: FileFacts) -> None:
        match = re.search(r"(?:^|/)app/(?:(.*)/)?route\.[jt]sx?$", facts.path)
        if match:
            parts = [p for p in (match.group(1) or "").split("/") if p and not re.fullmatch(r"\(.*\)|@.*", p)]
            for name in facts.exports:
                if name.lower() in HTTP_METHODS and name.isupper():
                    target = self.r.exported(facts.path, name)
                    handler = target.value if target and target.kind == "symbol" else None
                    line = self.r.symbols[handler].line if handler else 1
                    self.add_route(name, "/".join(parts), handler, facts.path, line, "next")
            return
        match = re.search(r"(?:^|/)pages/(api(?:/.*)?)\.[jt]sx?$", facts.path)
        if match and "default" in facts.exports:
            target = self.r.exported(facts.path, "default")
            handler = target.value if target and target.kind == "symbol" else None
            pattern = match.group(1).removesuffix("/index")
            self.add_route("ANY", pattern, handler, facts.path, self.r.symbols[handler].line if handler else 1, "next")

    def spring_routes(self, facts: FileFacts) -> None:
        by_target: dict[str, list[Call]] = {}
        above, above_known = self.r.spring_prefix(facts.path)
        for decorator in facts.decorators:
            by_target.setdefault(decorator.target, []).append(decorator.call)
        for target, on_method in by_target.items():
            owner = self.r.symbols[target].parent
            if self.r.symbols[target].kind != "method" or not owner:
                continue
            on_class = by_target.get(owner, [])
            if not any(a.name in ("RestController", "Controller") for a in on_class):
                continue
            bases = next((self.spring_paths(facts, owner, a) for a in on_class if a.name == "RequestMapping"), [("", True)])
            for annotation in on_method:
                if annotation.name in SPRING_MAPPINGS:
                    methods = [SPRING_MAPPINGS[annotation.name]]
                elif annotation.name == "RequestMapping":
                    given = annotation.kwargs.get("method")
                    listed = (given.items or [given]) if given else []
                    methods = [a.name.rsplit(".", 1)[-1] for a in listed if a.name] or ["ANY"]
                else:
                    continue
                for base, base_known in bases:
                    for own, known in self.spring_paths(facts, target, annotation):
                        for method in methods:
                            self.add_route(method, own, target, facts.path, annotation.line, "spring",
                                           known, _Place(join(above, base), base_known and above_known))

    def spring_paths(self, facts: FileFacts, scope: str, annotation: Call) -> list[tuple[str, bool]]:
        given = annotation.args[0] if annotation.args else annotation.kwargs.get("value") or annotation.kwargs.get("path")
        if given is None:
            return [("", True)]
        return [self.text_of(facts, scope, item) for item in (given.items or [given])]

    # --- HTTP calls -----------------------------------------------------

    def find_http_calls(self) -> None:
        """Direct calls first, then calls to project functions that wrap them."""
        wrappers: dict[str, tuple[Parts, int, str | tuple[str, int], str]] = {}
        for facts in self.r.files.values():
            if facts.language not in ("javascript", "typescript"):
                continue
            for call in facts.calls:
                request = self.read_request(facts, call)
                if request:
                    self.record(facts, call, *request, wrappers)
        for _ in range(3):
            found: dict[str, tuple[Parts, int, str | tuple[str, int], str]] = {}
            for facts in self.r.files.values():
                if facts.language not in ("javascript", "typescript"):
                    continue
                for call in facts.calls:
                    if call.kind != "calls":
                        continue
                    target = self.r.resolve(call)
                    if not target or target.value not in wrappers:
                        continue
                    parts, position, method, base = wrappers[target.value]
                    given = call.args[position] if position < len(call.args) else None
                    if given is None:
                        continue
                    param = self.r.files[target.value.split("::")[0]].params[target.value][position]
                    index = next(i for i, (k, v) in enumerate(parts)
                                 if k == "v" and v.split(".")[0] == param and v.count(".") <= 1)
                    if "." in parts[index][1]:  # fetch(options.url, options)
                        given = (given.fields or {}).get(parts[index][1].split(".")[1], Arg())
                    passed = given.parts or ([("v", given.name)] if given.name else None)
                    if passed is None:
                        continue
                    head, home = parts[:index], target.value.split("::")[0]
                    lead = flatten(self.r, home, target.value, head) if head else ("", False)
                    joined = ([("s", lead[0])] if lead[0] else [("v", "?")] if lead[1] else []) + passed + parts[index + 1 :]
                    chosen = self.method_from(call, method)
                    self.record(facts, call, joined, chosen, base, found)
            if not found:
                break
            wrappers = found

    def method_from(self, call: Call, method: str | tuple[str, int]) -> str | tuple[str, int]:
        if isinstance(method, str):
            return method
        kind, position = method
        argument = call.args[position] if position < len(call.args) else None
        if argument is None:
            return "GET"
        if kind == "options":
            if argument.fields is None:
                return "?"
            argument = argument.fields.get("method")
            if argument is None:
                return "GET"
        return argument.parts[0][1].upper() if argument.parts else "?"

    def record(self, facts: FileFacts, call: Call, parts: Parts, method: str | tuple[str, int], base: str,
               wrappers: dict[str, tuple[Parts, int, str | tuple[str, int], str]]) -> None:
        params = facts.params.get(call.caller, [])
        before = ""
        for kind, value in parts:
            # The URL comes from the caller, as `url` or `options.url`: this function is a wrapper.
            # In `/users/${id}` the parameter is only a value, so that is an ordinary call.
            starts = not before.strip("/") or bool(PATH_NAME.search(value))
            if kind == "v" and starts and value.count(".") <= 1 and value.split(".")[0] in params:
                wrappers[call.caller] = (parts, params.index(value.split(".")[0]), method, base)
                return
            before += value if kind == "s" else ""
        url, unknown = flatten(self.r, facts.path, call.caller, parts)
        if not url and unknown:
            self.http_calls.append(HttpCall(call.caller, _known(method), "", facts.path, call.line, note="URL is not known"))
            return
        host, rest = split_host(url)
        if host is None and base:
            base_host, base_path = split_host(base)
            host, rest = base_host, join(base_path, url)
        shown = (f"//{host}" if host else "") + (rest if rest.startswith("/") else "/" + rest)
        note = "base URL is not known" if unknown else ""
        self.http_calls.append(HttpCall(call.caller, _known(method), shown, facts.path, call.line, note=note))

    def read_request(self, facts: FileFacts, call: Call) -> tuple[Parts, str | tuple[str, int], str] | None:
        first = call.args[0] if call.args else None
        for argument in call.args[:2]:  # axios({url, method}) and generated API clients
            url = (argument.fields or {}).get("url")
            if url and url.parts and url.parts[0][1].startswith("/"):
                if "method" in argument.fields:
                    return url.parts, self.method_value(facts, call, argument.fields["method"]), ""
                if call.name in HTTP_METHODS and call.receiver:
                    return url.parts, call.name.upper(), ""
        if first is None:
            return None
        parts = first.parts or ([("v", first.name)] if first.name else None)
        if parts is None:
            return None
        if call.receiver in ((), ("window",), ("globalThis",)) and call.name == "fetch":
            target = self.r.lookup(facts.path, call.caller, "fetch") if not call.receiver else None
            if target and target.kind == "symbol":
                return None  # the project defines its own fetch
            return parts, self.fetch_method(facts, call), ""
        client = self.axios_base(facts, call)
        if client is None:
            return None
        if call.name in HTTP_METHODS:
            return parts, call.name.upper(), client
        return (parts, self.fetch_method(facts, call), client) if call.receiver == () else None

    def fetch_method(self, facts: FileFacts, call: Call) -> str | tuple[str, int]:
        options = call.args[1] if len(call.args) > 1 else None
        if options is None:
            return "GET"
        params = facts.params.get(call.caller, [])
        if options.fields is not None:
            if "method" in options.fields:
                return self.method_value(facts, call, options.fields["method"])
            return next((("options", i) for i, p in enumerate(params) if p in ("options", "opts", "init", "config")), "GET")
        return ("options", params.index(options.name)) if options.name in params else "?"

    def method_value(self, facts: FileFacts, call: Call, argument: Arg) -> str | tuple[str, int]:
        if argument.parts and argument.parts[0][0] == "s":
            return argument.parts[0][1].upper()
        params = facts.params.get(call.caller, [])
        return ("value", params.index(argument.name)) if argument.name in params else "?"

    def axios_base(self, facts: FileFacts, call: Call) -> str | None:
        """The base URL if this call goes through axios or an axios instance, else None."""
        owner = ".".join(call.receiver) if call.receiver else call.name
        if owner.endswith(")"):
            return None
        target = self.r.resolve_name(facts.path, call.caller, owner)
        if target and target.kind == "external" and target.value == "axios" and "." not in owner:
            return ""
        if target and target.kind == "symbol" and self.r.symbols[target.value].kind == "variable":
            symbol = self.r.symbols[target.value]
            home = self.r.files[symbol.path]
            init = home.inits.get((symbol.parent or home.module_id, symbol.name))
            if init and init.text == "axios.create":
                options = init.args[0].fields if init.args else None
                return self.text_of(home, home.module_id, (options or {}).get("baseURL"))[0]
        return None

    # --- connecting them ------------------------------------------------

    def connect(self) -> None:
        table = [(route, segments(route.pattern)) for route in self.routes]
        for call in self.http_calls:
            if not call.url:
                continue
            host, path = split_host(call.url)
            wanted = segments(path)
            local = host is None or bool(LOCAL_HOST.match(host))
            usable = [(r, s) for r, s in table if call.method in (r.method, "?") or r.method == "ANY"]
            scored = [(score, r) for r, s in usable if (score := matches(wanted, s)) is not None]
            certain = local and not call.note and call.method != "?"
            if not scored:  # a proxy or an unknown base URL can hide a prefix: accept one clear match only
                scored = [(score, r) for r, s in usable if (score := _suffix(wanted, s)) is not None]
                certain = False
            best = max((score for score, _ in scored), default=0)
            top = [r for score, r in scored if score == best]
            if not scored:
                call.note = "calls an external service" if not local else NO_ROUTE
            elif len(top) > 1:
                call.note = "matches more than one route: " + ", ".join(r.id.removeprefix("route::") for r in top[:3])
            else:
                call.route = top[0].id
                call.confidence = EXACT if certain and top[0].confidence == EXACT else LIKELY
                call.note = ""
                self.edges.append(Edge(call.caller, top[0].id, "http", call.path, call.line, call.confidence,
                                       f"{call.method} {call.url}"))


def _flat(arguments: list[Arg]) -> list[Arg]:
    """Express accepts lists of middleware: `[auth, admin]`."""
    return [item for a in arguments for item in (a.items if a.items is not None else [a])]


def _known(method: str | tuple[str, int]) -> str:
    return method if isinstance(method, str) else "?"


def _suffix(call: list[str], route: list[str]) -> int | None:
    if not call or not route or len(call) == len(route) or not any(p not in (PARAM, "**") for p in call):
        return None
    size = min(len(call), len(route))
    tail = matches(call[-size:], route[-size:])
    literal = any(p not in (PARAM, "**") for p in route[-size:])
    return tail if tail is not None and literal else None
