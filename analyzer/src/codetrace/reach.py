"""What a function certainly reaches, and what it might reach.

A right answer needs proof, and so does a wrong option. "No link was found" is not proof,
because the analyzer can miss links. So there are two answers to "does A reach B?":

- `must`  follows only proven links. If B is in it, A can reach B.
- `may`   follows every name that A mentions, to everything that name could stand for.
          If B is not in it, A cannot reach B, unless the code picks functions while it
          runs, in which case `opaque` is set and nothing can be ruled out.

Anything between the two is unknown, and no question may depend on it.
"""

from __future__ import annotations

import re
from bisect import bisect_right
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field

from .analyze import Workspace
from .discover import is_test
from .model import EXACT, DbOp, Edge
from .syntax import balanced, value_at

NAME = r"[A-Za-z_$][\w$]*"
WORD = re.compile(NAME)
TOKEN = re.compile(rf"((?:(?<!\.)\??\.|::)\s*)?({NAME})")
CALLED_MEMBER = re.compile(rf"\.\s*({NAME})\s*(?:\?\.)?\(")
TOO_MANY = 4000  # names one function might lead to
GLOBALS = frozenset({"console", "JSON", "Math", "Object", "Array", "Date", "Number", "String", "Promise", "document",
                     "window", "localStorage", "sessionStorage", "navigator", "process"})
KEYWORDS = frozenset("""
    abstract and as assert async await break case catch class const continue def default del delete do elif else enum
    except export extends false finally final for from function if implements import in instanceof interface is lambda
    let new nonlocal not null of or pass private protected public raise readonly return static switch this throw true
    try type typeof undefined var void while with yield None True False self
""".split())  # noqa: SIM905
RUNS = {"calls", "creates", "depends", "implements"}

# Code that picks what to run by a computed name, or hands work to listeners.
OPAQUE_NAMES = {"getattr", "eval", "exec", "__import__", "importlib", "Reflect", "globals", "takeEvery", "takeLatest"}
OPAQUE_MEMBERS = {"emit", "trigger", "fire", "dispatchEvent", "publish", "publishEvent", "send_signal", "delay", "apply_async",
                  "newInstance", "invoke", "import_module"}
COMPUTED_CALL = re.compile(r"\w\s*\[(?!\s*\d+\s*\])[^\]\n]*\]\s*\(")
GENERATED_HOOK = re.compile(r"^use[A-Z]\w*(Mutation|Query)$")
# Parameters that a framework fills in. The second group only counts next to other parameters: `(req, res, next)`.
FRAMEWORK_CALLBACKS = {"resolve", "reject", "dispatch", "getState", "thunkAPI", "super"}
FRAMEWORK_CALLBACKS_BESIDE = {"next", "set", "get"}

BOUND = re.compile(rf"(?<![\w$.])[\"']?({NAME})[\"']?\s*(?::|=(?![=>]))\s*(?=[\w$({{\[\"'`!])|\.({NAME})\s*=(?![=>])\s*")
ASSIGNMENT = re.compile(r"^([^=\n]{1,300}?)=(?![=>])", re.MULTILINE)
UNPACKED = re.compile(r"\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}\s*(?::\s*[^=\n]+)?=(?!=)|\(\s*\{([^{}]*)\}")
LISTENERS = re.compile(r"redux-saga|redux-observable|createListenerMiddleware|\bblinker\b|\bSignal\(|\bconnect_via\b|@receiver\b")
TELLS_LISTENERS = {"dispatch", "send", "send_async", "send_robust"}
INTERCEPTOR = re.compile(r"\binterceptors\s*\.\s*\w+\s*\.\s*use\s*\(")
MODULE_TEXT = re.compile(r"(?:\bfrom|\bimport|\brequire\s*\(|\bimport\s*\()\s*[\"']([^\"']+)[\"']")
LOADED = re.compile(r"\b(?:require|import)\s*\(\s*[\"']([^\"']+)[\"']")  # a module loaded inside a function
DYNAMIC_IMPORT = re.compile(r"\b(?:require|import)\s*\(\s*[^\"'\s)]")

# Method names that might change stored data when the analyzer couldn't tell what they belong to.
MIGHT_CHANGE = re.compile(
    r"^(save|create|insert|update|delete|remove|destroy|add|merge|exec|query|upsert|persist|bulk|store|drop|increment"
    r"|decrement|raw|run|find\w+And\w+|get_or_create|replace_?one)", re.IGNORECASE)
CERTAINLY_CHANGES = re.compile(r"^(insert|update|delete|replace)_?(one|many)$|^bulk_?write$", re.IGNORECASE)
RUNS_QUERY = {"exec", "query", "run"}  # the end of a chain such as `User.find().exec()`
# Writes whose real target can't be read from the code: Prisma can write to related models, SQL names tables, and a
# MyBatis mapper can write to anything.
UNCLEAR_WRITES = {"Prisma", "SQL", "MyBatis"}
# Code that runs by itself when data is saved or deleted.
HOOK = re.compile(
    r"\.(?:pre|post)(\()\s*\[?\s*[\"'](?:save|validate|remove|init|insertMany|(?:update|delete|find|count)\w*)[\"']"
    r"|listens_for|event\.listen\(|@receiver\b|@Aspect\b|@(?:Pre|Post)(?:Persist|Update|Remove)\b")
# These save every change made to an object, so a change can happen without naming the model.
SAVES_CHANGES = {"SQLAlchemy", "Flask-SQLAlchemy", "Spring Data"}


Token = tuple[bool, str, str]  # (follows a dot, name, what the chain starts with)
Node = tuple[str, ...]  # ("symbol", id), ("property", program, name) or ("variable", file, scope, name)


@dataclass
class May:
    symbols: set[str] = field(default_factory=set)
    words: set[str] = field(default_factory=set)
    opaque: str = ""  # why nothing can be ruled out
    given: set[tuple[str, str]] = field(default_factory=set)  # (function, parameter) called without knowing its value


@dataclass
class Step:
    next: set[Node] = field(default_factory=set)
    words: set[str] = field(default_factory=set)
    opaque: str = ""
    given: set[tuple[str, str]] = field(default_factory=set)


def tokens(text: str) -> list[Token]:
    """The names in a piece of code. Each property remembers the start of its chain: `a` for both `b` and `c` in `a.b.c`."""
    found: dict[Token, None] = {}
    root, end = "", -1
    for match in TOKEN.finditer(text):
        member, name = bool(match.group(1)), match.group(2)
        if not member:
            root = name
        elif text[end:match.start()].strip() or end < 0:  # `f(x).name`, `(a || b).name`: the start isn't a plain name
            root = ""
        end = match.end()
        if member or name not in KEYWORDS:
            found[(member, name, root if member else "")] = None
    return list(found)


class Reach:
    def __init__(self, space: Workspace):
        self.space, self.project = space, space.project
        self.symbols = self.project.symbols
        self.out: dict[str, list[Edge]] = defaultdict(list)
        for edge in self.project.edges:
            self.out[edge.src].append(edge)
        self.program = self._programs()
        self.named: dict[tuple[str, str], set[str]] = defaultdict(set)  # (program, name) -> symbols
        self.children: dict[str, list[str]] = defaultdict(list)
        for symbol in self.symbols.values():
            if symbol.kind != "module" and not is_test(symbol.path):
                self.named[(self.program[symbol.path], symbol.name.rsplit(".", 1)[-1])].add(symbol.id)
                self.children[symbol.parent or f"{symbol.path}::"].append(symbol.id)
        self.operations: dict[str, list[DbOp]] = defaultdict(list)
        for op in self.project.db_ops:
            self.operations[op.caller].append(op)
        self.unresolved = defaultdict(list)
        for item in self.project.unresolved:
            self.unresolved[item.caller].append(item)
        self._text: dict[str, str] = {}
        self._may: dict[str, May] = {}
        self._steps: dict[Node, Step] = {}
        self._sets: dict[str, dict[str, set[Token]]] = {}
        self._unpacks: dict[str, set[str]] = {}
        self._names: dict[str, set[str]] = {}
        self._listening = {self.program[p] for p, text in self.space.sources.items()
                           if p in self.program and LISTENERS.search(text.decode("utf-8", "replace"))}
        self.called_members = {(self.program[p], name) for p in self.space.files
                               for name in CALLED_MEMBER.findall(self.space.sources[p].decode("utf-8", "replace"))}
        self.bound = self._bound_names()
        texts = [text.decode("utf-8", "replace") for path, text in self.space.sources.items() if not is_test(path)]
        self._custom_writes = any("@Modifying" in text for text in texts)
        self._hooked: set[str] = set()
        for text in texts:
            for match in HOOK.finditer(text):  # a Mongoose hook shows its code; other listeners may be anywhere in the file
                self._hooked |= set(WORD.findall(balanced(text, match.start(1)) if match.group(1) else text))

    # --- proven ---------------------------------------------------------

    def must(self, start: str, kinds: set[str] = RUNS) -> dict[str, list[Edge]]:
        """Every symbol reached through proven links, with the shortest chain that leads there."""
        found: dict[str, list[Edge]] = {start: []}
        queue = [start]
        for symbol in queue:
            for edge in sorted(self.out[symbol], key=lambda e: e.line):
                if edge.kind in kinds and edge.confidence == EXACT and edge.dst not in found:
                    found[edge.dst] = [*found[symbol], edge]
                    queue.append(edge.dst)
        return found

    # --- preparation ----------------------------------------------------

    def _programs(self) -> dict[str, str]:
        """Files that can run together. A server and a web page only meet over HTTP."""
        home = {path: path for path in self.space.files}

        def top(path: str) -> str:
            while home[path] != path:
                home[path] = home[home[path]]
                path = home[path]
            return path

        scripts = [p for p, f in self.space.files.items() if f.language in ("javascript", "typescript")]
        dynamic = False
        for path in scripts:
            text = self.space.sources[path].decode("utf-8", "replace")
            dynamic |= bool(DYNAMIC_IMPORT.search(text))
            for module in MODULE_TEXT.findall(text):
                other = self.space.resolver.find_js(path, module)
                if other:
                    home[top(path)] = top(other)
        for language in ("python", "java", *(("javascript",) if dynamic else ())):
            group = scripts if language == "javascript" else [p for p, f in self.space.files.items() if f.language == language]
            for path in group:
                home[top(path)] = top(group[0])
        return {path: top(path) for path in self.space.files}

    def _bound_names(self) -> dict[tuple[str, str], list[tuple[str, str, list[Token]]]]:
        """(program, property) -> where it is given a value: `onSave={save}`, `{ login: doLogin }`, `this.f = g`."""
        found: dict[tuple[str, str], list[tuple[str, str, list[Token]]]] = defaultdict(list)
        for path, facts in self.space.files.items():
            if is_test(path) or facts.language == "java":
                continue
            text = self.space.sources[path].decode("utf-8", "replace")
            own = {(s.name.rsplit(".", 1)[-1], s.line) for s in facts.symbols.values()}
            scopes = sorted((s.end_line - s.line, s.line, s.end_line, s.id) for s in facts.symbols.values())
            starts = [0, *(m.end() for m in re.finditer("\n", text))]
            for match in BOUND.finditer(text):
                name = match.group(1) or match.group(2)
                line = bisect_right(starts, match.start(1) if match.group(1) else match.start(2))
                if (name, line) in own:  # a function with a name of its own, which is followed by that name
                    continue
                scope = next(sid for _, first, last, sid in scopes if first <= line <= last)
                found[(self.program[path], name)].append((path, scope, tokens(value_at(text, match.end()))))
            for alias in facts.imports:  # `import { save as go }`, then `{ go }` elsewhere
                target = self.space.resolver.lookup(path, facts.module_id, alias)
                if target and target.kind == "symbol" and self.symbols[target.value].name.rsplit(".", 1)[-1] != alias:
                    found[(self.program[path], alias)].append((path, facts.module_id, [(False, alias, "")]))
        return found

    def text(self, symbol_id: str) -> str:
        """The source of a symbol. For a class, only what runs when it is created."""
        if symbol_id in self._text:
            return self._text[symbol_id]
        symbol = self.symbols[symbol_id]
        hidden: set[int] = set()
        if symbol.kind in ("class", "interface") and not self._has_outside_base(symbol_id):
            for child in self.children[symbol_id]:
                inner = self.symbols[child]
                created = inner.name in ("constructor", symbol.name) or inner.name.startswith("__")
                if inner.kind == "method" and not created:
                    hidden.update(range(inner.line, inner.end_line + 1))
        lines = self.space.lines(symbol.path)
        shown = [lines[i - 1] for i in range(symbol.line, min(symbol.end_line, len(lines)) + 1) if i not in hidden]
        self._text[symbol_id] = "\n".join(shown)
        return self._text[symbol_id]

    def _has_outside_base(self, class_id: str) -> bool:
        """A library base class can call any method: a React component's `render`, for example."""
        symbol = self.symbols[class_id]
        for base in self.space.files[symbol.path].bases.get(class_id, []):
            name = re.split(r"[.]", base.split("<")[0])[-1]
            if (self.program[symbol.path], name) not in self.named and name not in ("object", "Exception", "Error", "ABC"):
                return True
        return False

    # --- possible -------------------------------------------------------

    def may(self, start: str) -> May:
        if start not in self._may:
            result = self._may[start] = May()
            queue: list[Node] = [("symbol", start)]
            seen = set(queue)
            for node in queue:
                if len(queue) > TOO_MANY:
                    result.opaque = result.opaque or f"{start} might reach too much to rule anything out"
                    break
                step = self._step(node)
                if node[0] == "symbol":
                    result.symbols.add(node[1])
                result.words |= step.words
                result.given |= step.given
                result.opaque = result.opaque or step.opaque
                for following in step.next:
                    if following not in seen:
                        seen.add(following)
                        queue.append(following)
            for owner, name in sorted(result.given):  # a function it is given: known only if whoever gives it is included
                if owner == start or owner not in result.symbols:
                    result.opaque = result.opaque or f"{owner} calls `{name}`, which it is given"
        return self._may[start]

    def _step(self, node: Node) -> Step:
        """Where one symbol, property or variable leads directly."""
        if node not in self._steps:
            self._steps[node] = step = Step()
            if node[0] == "symbol":
                self._step_symbol(node[1], step)
            elif node[0] == "property":
                _, program, name = node
                step.next |= {("symbol", s) for s in self.named.get((program, name), ()) if self._is_code(s)}
                for path, scope, value in self.bound.get((program, name), ()):
                    self._follow(path, scope, value, step)
                    if (program, name) in self.called_members and (given := self._parameter(path, scope, value)):
                        step.opaque = step.opaque or f"`{name}` runs `{given}`, which {scope} is given"
            else:
                _, path, at, name = node
                while at:
                    if name in self._unpacked(at):
                        step.next.add(("property", self.program[path], name))
                    if self.symbols[at].kind not in ("class", "interface"):
                        self._follow(path, at, self.declared(path, at, name), step)
                    at = self.symbols[at].parent or (f"{path}::" if self.symbols[at].kind != "module" else None)
        return self._steps[node]

    def _step_symbol(self, symbol_id: str, step: Step) -> None:
        symbol, text = self.symbols[symbol_id], self.text(symbol_id)
        step.next |= {("symbol", e.dst) for e in self.out[symbol_id] if self._is_code(e.dst)}
        if COMPUTED_CALL.search(text):
            step.opaque = f"{symbol_id} calls something by a computed name"
        written = tokens(text)
        step.words = set(WORD.findall(text))
        self._follow(symbol.path, symbol_id, written, step)
        if self.space.files[symbol.path].language in ("javascript", "typescript"):
            for module in LOADED.findall(text):  # `require("./b")()` runs what that file exports
                self._follow_default(self.space.resolver.find_js(symbol.path, module), step)
        params = self.space.files[symbol.path].params
        at: str | None = symbol_id
        while at:
            for name in params.get(at, ()):
                component = self.symbols[at].name[:1].isupper()  # its parameters are properties, followed by name
                filled_in = name in FRAMEWORK_CALLBACKS or (name in FRAMEWORK_CALLBACKS_BESIDE and len(params[at]) > 1)
                if name in step.words and not filled_in and not component and re.search(
                        rf"(?<![\w$.]){re.escape(name)}\s*\(", text):
                    step.given.add((at, name))
            at = self.symbols[at].parent

    def _follow(self, path: str, scope: str, written: Iterable[Token], step: Step) -> None:
        """Turn the names in a piece of code into what they could stand for."""
        java, program = self.space.files[path].language == "java", self.program[path]
        for member, name, root in written:
            if name in (OPAQUE_MEMBERS if member else OPAQUE_NAMES) or (name in TELLS_LISTENERS and program in self._listening):
                step.opaque = step.opaque or f"{scope} uses `{name}`"
            if member and not java and root and self._from_library(path, scope, root):
                continue
            if member and name == "exports" and root == "module":  # not a property that files share
                continue
            # `(await import("./b")).default` names its module: see _step_symbol
            if member and name == "default" and (root or not LOADED.search(self.text(scope))):
                for other, home in self.program.items():
                    if home == program:
                        self._follow_default(other, step)
            if member or java:
                if (program, name) in self.named or (program, name) in self.bound:
                    step.next.add(("property", program, name))
                continue
            target = self.space.resolver.lookup(path, scope, name)
            if target and target.kind == "symbol":
                if self._is_code(target.value):
                    step.next.add(("symbol", target.value))
                if self.symbols[target.value].kind == "variable":
                    step.next.add(("variable", path, f"{path}::", name))
            elif not target or target.kind not in ("external", "module"):
                if GENERATED_HOOK.match(name):
                    step.opaque = step.opaque or f"{scope} uses `{name}`"
                if name in self._set_in(path, scope):
                    step.next.add(("variable", path, scope, name))

    def _follow_default(self, path: str | None, step: Step) -> None:
        target = self.space.resolver.exported(path, "default") if path in self.space.files else None
        if target and target.kind == "symbol" and self._is_code(target.value):
            step.next.add(("symbol", target.value))

    def _parameter(self, path: str, scope: str, value: list[Token]) -> str:
        """The parameter that a property is set to: `this.go = go` in a constructor."""
        names = {name for member, name, _ in value if not member}
        at: str | None = scope
        while at and len(value) == 1:
            if found := names & set(self.space.files[path].params.get(at, ())):
                return found.pop()
            at = self.symbols[at].parent
        return ""

    def _from_library(self, path: str, scope: str, root: str) -> bool:
        """`toast.error(...)`: what a library's object does isn't in this project."""
        target = self.space.resolver.lookup(path, scope, root)
        if target:
            return target.kind == "external" and root in self.space.files[path].imports
        return root in GLOBALS and root not in self._set_in(path, scope)

    def _set_in(self, path: str, scope: str) -> set[str]:
        """Every name given a value in a scope or around it."""
        if scope not in self._names:
            self.declared(path, scope, "")
            parent = self.symbols[scope].parent or (f"{path}::" if self.symbols[scope].kind != "module" else None)
            around = self._set_in(path, parent) if parent else set()
            self._names[scope] = around | self._sets[scope].keys() | self._unpacked(scope)
        return self._names[scope]

    def _is_code(self, symbol_id: str) -> bool:
        symbol = self.symbols.get(symbol_id)
        return bool(symbol) and symbol.kind != "module" and not is_test(symbol.path)

    def _unpacked(self, scope: str) -> set[str]:
        """Names taken out of an object: `const { login } = useAuth()`."""
        if scope not in self._unpacks:
            found = UNPACKED.finditer(self.text(scope))
            self._unpacks[scope] = {w for m in found for w in WORD.findall(m.group(1) or m.group(2) or "")}
        return self._unpacks[scope]

    def declared(self, path: str, scope: str | None, name: str) -> list[Token]:
        """The words in every statement of a scope that sets `name`."""
        scope = scope or f"{path}::"
        if scope not in self._sets:
            found: dict[str, set[Token]] = defaultdict(set)
            source = self.text(scope)
            for match in ASSIGNMENT.finditer(source):
                value = tokens(balanced(source, match.end()))
                for word in set(WORD.findall(match.group(1))) - KEYWORDS:
                    found[word].update(value)
            self._sets[scope] = found
        return sorted(self._sets[scope].get(name, ()))

    def around_requests(self, start: str) -> set[str]:
        """Axios interceptors run with every request, and can send requests of their own."""
        found: set[str] = set()
        program = self.program[self.symbols[start].path]
        for path, text in self.space.sources.items():
            if self.program.get(path) == program and INTERCEPTOR.search(text.decode("utf-8", "replace")):
                may = self.may(self.space.files[path].module_id)
                found |= may.symbols
        return found

    # --- database -------------------------------------------------------

    def may_change(self, starts: Iterable[str], models: Iterable[str]) -> tuple[set[str], str]:
        """(models that might be changed, why that can't be known)."""
        targets: set[str] = set()
        words: set[str] = set()
        saves_changes = False
        for start in starts:
            may = self.may(start)
            if may.opaque:
                return targets, may.opaque
            words |= may.words
            for symbol in may.symbols:
                for op in self.operations[symbol]:
                    saves_changes |= op.api in SAVES_CHANGES
                    if op.api == "Spring Data" and self._custom_writes:
                        return targets, "a repository has its own @Modifying queries"
                    if op.action == "read":
                        continue
                    if op.target is None or op.api in UNCLEAR_WRITES:
                        return targets, f"{op.api} at {op.path}:{op.line}"
                    targets.add(op.target)
                for item in self.unresolved[symbol]:
                    name = item.text.rsplit(".", 1)[-1]
                    chained = self._continues_operation(item.caller, item.text)
                    if (item.caller, item.text) in self.space.understood or (chained and name in RUNS_QUERY):
                        continue
                    pattern = CERTAINLY_CHANGES if item.reason == "external" and not chained else MIGHT_CHANGE
                    if pattern.match(name):
                        return targets, f"{item.text} at {item.path}:{item.line}"
        if targets:  # code that runs by itself after a change
            targets |= {m for m in models if m in self._hooked}
        if saves_changes:
            text = " ".join(words).lower().replace("_", "")
            targets |= {m for m in models if m.lower().replace("_", "") in text}
        return targets, ""

    def _continues_operation(self, caller: str, text: str) -> bool:
        """Whether a call is chained to a known operation: `User.find().remove()`."""
        return any(c == caller and text.startswith(known + "()") for c, known in self.space.understood)
