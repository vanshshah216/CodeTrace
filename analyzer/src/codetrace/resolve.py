"""Work out which definition a name refers to, across files.

Nothing here guesses. A name is resolved through scope, imports and declared
types, or it is reported as unresolved with a reason.
"""

from __future__ import annotations

import json
import posixpath
import re
from collections import defaultdict
from dataclasses import dataclass

from .facts import Arg, Call, FileFacts, Import, Parts

JS_SUFFIXES = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs")
MAX_DEPTH = 12
BOXED = {"int": "Integer", "char": "Character"} | {t: t.title() for t in ("long", "double", "float", "boolean", "short", "byte")}
Types = list[str | None]  # the type of each argument in a call, where it is known


@dataclass(frozen=True)
class Target:
    kind: str  # symbol, module, instance, external, local, unknown
    value: str = ""


UNKNOWN = Target("unknown")
LOCAL = Target("local")


class Resolver:
    def __init__(self, files: dict[str, FileFacts], configs: dict[str, str] | None = None):
        self.files = files
        self.symbols = {sid: s for f in files.values() for sid, s in f.symbols.items()}
        self.python_modules: dict[str, list[str]] = defaultdict(list)
        self.java_types: dict[str, list[tuple[str, str]]] = defaultdict(list)
        for path, facts in files.items():
            if facts.language == "python":
                stem = path[:-3].removesuffix("/__init__")
                self.python_modules[stem.rsplit("/", 1)[-1]].append(path)
            elif facts.language == "java":
                for symbol in facts.symbols.values():
                    if symbol.kind in ("class", "interface"):
                        self.java_types[symbol.name].append((facts.package, symbol.id))
        self._open: set[tuple[str, str]] = set()
        self._read_js_configs(configs or {})

    # --- finding files --------------------------------------------------

    def _read_js_configs(self, configs: dict[str, str]) -> None:
        self.js_paths: list[tuple[str, str, list[str]]] = []  # (config dir, pattern, targets)
        self.js_packages: dict[str, str] = {}
        self.spring_prefixes: dict[str, set[str]] = defaultdict(set)  # module folder -> prefixes in its settings
        for path, content in configs.items():
            folder, name = posixpath.split(path)
            if not name.endswith(".json"):
                profile = "-" in name  # application-prod.yml only counts when that profile is on
                self.spring_prefixes[folder.split("src/main/")[0].rstrip("/")] |= {content, "?"} if profile else {content}
                continue
            data = _read_json(content)
            if name == "package.json":
                if isinstance(data.get("name"), str):
                    self.js_packages[data["name"]] = folder
                continue
            options = data.get("compilerOptions") or {}
            base = posixpath.normpath(posixpath.join(folder, options.get("baseUrl") or "."))
            for pattern, targets in (options.get("paths") or {}).items():
                self.js_paths.append((folder, pattern, [posixpath.join(base, t) for t in targets]))
            if options.get("baseUrl"):
                self.js_paths.append((folder, "*", [posixpath.join(base, "*")]))
        self.js_paths.sort(key=lambda p: (-len(p[0]), p[1] == "*"))

    def spring_prefix(self, path: str) -> tuple[str, bool]:
        """(the path in front of every Spring route in a file, whether that is certain)."""
        folders = [f for f in self.spring_prefixes if not f or path.startswith(f + "/")]
        found = self.spring_prefixes[max(folders, key=len)] if folders else {""}
        known = len(found) == 1 and not any("$" in p for p in found)
        return next((p for p in sorted(found) if p != "?"), ""), known

    def find_js(self, importer: str, module: str) -> str | None:
        folder = posixpath.dirname(importer)
        if module.startswith("."):
            return self._js_file(posixpath.normpath(posixpath.join(folder, module)))
        for root, pattern, targets in self.js_paths:
            if root and not importer.startswith(root + "/"):
                continue
            prefix, star, suffix = pattern.partition("*")
            if star and module.startswith(prefix) and module.endswith(suffix):
                rest = module[len(prefix) : len(module) - len(suffix)]
            elif not star and module == pattern:
                rest = ""
            else:
                continue
            for target in targets:
                found = self._js_file(posixpath.normpath(target.replace("*", rest)))
                if found:
                    return found
        if module.startswith(("@/", "~/")):  # the usual alias when it is set in a bundler config
            while True:
                for base in ("src", "."):
                    found = self._js_file(posixpath.normpath(posixpath.join(folder, base, module[2:])))
                    if found:
                        return found
                if not folder:
                    break
                folder = posixpath.dirname(folder)
        for name, root in self.js_packages.items():
            if module == name or module.startswith(name + "/"):
                rest = module[len(name) + 1 :]
                for base in ("src", "."):
                    found = self._js_file(posixpath.normpath(posixpath.join(root, base, rest)))
                    if found:
                        return found
        return None

    def _js_file(self, base: str) -> str | None:
        candidates = [base, *(base + s for s in JS_SUFFIXES), *(f"{base}/index{s}" for s in JS_SUFFIXES)]
        if base.endswith((".js", ".jsx")):  # TypeScript projects import "./x.js" for x.ts
            stem = base.rsplit(".", 1)[0]
            candidates += [stem + ".ts", stem + ".tsx"]
        return next((c.removeprefix("./") for c in candidates if c.removeprefix("./") in self.files), None)

    def find_python(self, importer: str, module: str) -> str | None:
        if module.startswith("."):
            rest = module.lstrip(".")
            folder = posixpath.dirname(importer)
            for _ in range(len(module) - len(rest) - 1):
                folder = posixpath.dirname(folder)
            base = posixpath.join(folder, *rest.split(".")) if rest else folder
            return next((c for c in (f"{base}.py", f"{base}/__init__.py") if c in self.files), None)
        tail = module.replace(".", "/")
        matches = [
            path
            for path in self.python_modules.get(tail.rsplit("/", 1)[-1], [])
            if ("/" + path[:-3].removesuffix("/__init__")).endswith("/" + tail)
        ]
        # Imports start from a folder that isn't itself a package. Then prefer the closest to the importer.
        def in_package(path: str) -> bool:
            root = path[:-3].removesuffix("/__init__")[: -len(tail)]
            return f"{root}__init__.py" in self.files

        matches.sort(key=lambda p: (in_package(p), -len(posixpath.commonprefix([p, importer])), len(p)))
        return matches[0] if matches else None

    # --- names ----------------------------------------------------------

    def lookup(self, file: str, scope: str, name: str) -> Target | None:
        facts = self.files[file]
        while scope and scope != facts.module_id:
            symbol = facts.symbols[scope]
            is_type = symbol.kind in ("class", "interface")
            if not is_type or facts.language == "java":
                if f"{scope}.{name}" in facts.symbols and not (is_type and facts.language == "java"):
                    return Target("symbol", f"{scope}.{name}")
                if (scope, name) in facts.types or (scope, name) in facts.locals:
                    return self.value_of(facts, (scope, name))
            scope = symbol.parent or facts.module_id
        return self.lookup_module(file, name)

    def value_of(self, facts: FileFacts, key: tuple[str, str]) -> Target:
        """What a variable holds: its declared type, or what the call that made it returns."""
        if key in facts.reassigned or key in self._open:
            return LOCAL
        if key in facts.types:
            return self.instance_of(facts.path, facts.types[key])
        if key in facts.inits:
            self._open.add(key)  # x = x.next() must not loop
            try:
                made = self.result_of(self.resolve(facts.inits[key]))
            finally:
                self._open.discard(key)
            if made and made.kind == "instance":
                return made
        return LOCAL

    def lookup_module(self, file: str, name: str, depth: int = 0) -> Target | None:
        if depth > MAX_DEPTH:
            return None
        facts = self.files[file]
        if f"{file}::{name}" in facts.symbols:
            return Target("symbol", f"{file}::{name}")
        if name in facts.imports:
            return self.resolve_import(file, facts.imports[name], depth + 1)
        key = (facts.module_id, name)
        if key in facts.types and key not in self._open:
            self._open.add(key)  # `x: x = 1` names itself as its type
            try:
                return self.instance_of(file, facts.types[key])
            finally:
                self._open.discard(key)
        if facts.language == "java":
            return self.find_java_type(file, name)
        for module in facts.star_imports:
            path = self.find_python(file, module)
            found = self.lookup_module(path, name, depth + 1) if path else None
            if found:
                return found
        if (facts.module_id, name) in facts.locals:
            return LOCAL
        return None

    def find_java_type(self, file: str, name: str) -> Target | None:
        facts = self.files[file]
        candidates = self.java_types.get(name, [])
        for package in (facts.package, *facts.star_imports):
            for owner, symbol_id in candidates:
                if owner == package:
                    return Target("symbol", symbol_id)
        return None

    def resolve_import(self, file: str, item: Import, depth: int = 0) -> Target | None:
        language = self.files[file].language
        if language == "java":
            for owner, symbol_id in self.java_types.get(item.name or "", []):
                if owner == item.module:
                    return Target("symbol", symbol_id)
            return Target("external", item.module)
        if language == "python":
            path = self.find_python(file, item.module)
            if item.name is None:
                return Target("module", path) if path else Target("external", item.module)
            if path:
                found = self.exported(path, item.name, depth)
                if found:
                    return found
            dot = "" if item.module.endswith(".") else "."
            submodule = self.find_python(file, f"{item.module}{dot}{item.name}")
            if submodule:
                return Target("module", submodule)
            return UNKNOWN if path else Target("external", item.module)
        path = self.find_js(file, item.module)
        if path is None:
            return UNKNOWN if item.module.startswith(".") else Target("external", item.module)
        if item.name is None:
            return Target("module", path)
        return self.exported(path, item.name, depth) or UNKNOWN

    def exported(self, path: str, name: str, depth: int = 0) -> Target | None:
        if depth > MAX_DEPTH:
            return None
        facts = self.files[path]
        if facts.language == "python":
            return self.lookup_module(path, name, depth + 1)
        if name in facts.exports:
            return self.lookup_module(path, facts.exports[name], depth + 1)
        for alias, module, original in facts.reexports:
            if alias not in (name, "*"):
                continue
            source = self.find_js(path, module)
            if original is None and source:  # exports.users = require("./users")
                return self.exported(source, "default", depth + 1) or Target("module", source)
            found = self.exported(source, name if alias == "*" else original, depth + 1) if source else None
            if found:
                return found
        return None

    # --- types and members ----------------------------------------------

    def instance_of(self, file: str, type_name: str) -> Target:
        head, *rest = type_name.split(".")
        target = self.lookup_module(file, head)
        for part in rest:
            target = self.member(target, part) if target else None
        target = self.callable(target)
        if target and target.kind == "symbol" and self.symbols[target.value].kind in ("class", "interface"):
            return Target("instance", target.value)
        return target if target and target.kind == "external" else UNKNOWN

    def callable(self, target: Target | None) -> Target | None:
        """`const User = require("./user")` names a module, but using it means its default export."""
        if target and target.kind == "module" and self.files[target.value].language != "python":
            return self.exported(target.value, "default")
        return target

    def as_value(self, target: Target | None) -> Target | None:
        """TypeScript lets an interface and a constant share a name. Only the constant can be used as a value."""
        if target and target.kind == "symbol" and self.symbols[target.value].kind == "interface":
            other = self.symbols.get(f"{target.value}#2")
            if other and other.language == "typescript" and other.kind != "interface":
                return Target("symbol", other.id)
        return target

    def member(self, target: Target, name: str, types: Types | None = None) -> Target | None:
        if target.kind in ("external", "unknown", "local"):
            return target
        if target.kind == "module":
            found = self.exported(target.value, name)
            if found:
                return found
            if self.files[target.value].language == "python":
                folder = target.value.removesuffix("/__init__.py")
                child = next((c for c in (f"{folder}/{name}.py", f"{folder}/{name}/__init__.py") if c in self.files), None)
                return Target("module", child) if child else None
            default = self.exported(target.value, "default")
            return self.member(default, name, types) if default and default.kind != "module" else None
        symbol = self.symbols[target.value]
        if symbol.kind in ("class", "interface"):
            return self.find_member(symbol.id, name, types)
        if f"{symbol.id}.{name}" in self.symbols:
            return Target("symbol", f"{symbol.id}.{name}")
        if symbol.kind == "variable":
            facts = self.files[symbol.path]
            key = (symbol.parent or facts.module_id, symbol.name)
            if key in facts.reassigned or key in self._open:
                return UNKNOWN
            if key in facts.types:
                return self.member(self.instance_of(symbol.path, facts.types[key]), name, types)
            if key in facts.inits:
                self._open.add(key)  # `df = df.dropna()` must not loop
                try:
                    made_by = self.resolve(facts.inits[key])
                finally:
                    self._open.discard(key)
                if made_by and made_by.kind == "external":
                    return made_by
        return UNKNOWN

    def find_member(self, class_id: str, name: str, types: Types | None = None, depth: int = 0) -> Target | None:
        if depth > MAX_DEPTH:
            return None
        facts = self.files[self.symbols[class_id].path]
        overloads = [f"{class_id}.{name}"]
        while f"{class_id}.{name}#{len(overloads) + 1}" in facts.symbols:
            overloads.append(f"{class_id}.{name}#{len(overloads) + 1}")
        if overloads[0] in facts.symbols:
            if len(overloads) == 1 or facts.language != "java":
                return Target("symbol", overloads[0])
            return self.pick_overload(facts, overloads, types)
        if (class_id, name) in facts.types:
            return self.instance_of(facts.path, facts.types[(class_id, name)])
        for base in facts.bases.get(class_id, []):
            owner = self.instance_of(facts.path, base.split("<")[0])
            if owner.kind == "external":
                return owner
            if owner.kind == "instance" and owner.value != class_id:
                found = self.find_member(owner.value, name, types, depth + 1)
                if found:
                    return found
        return None

    def pick_overload(self, facts: FileFacts, overloads: list[str], types: Types | None) -> Target:
        """Choose by argument count, then by argument type. If that isn't decisive, don't choose."""
        same = [o for o in overloads if types is not None and len(facts.signatures.get(o, [])) == len(types)]
        if len(same) > 1:
            same = [
                o for o in same
                if any(types) and all(given is None or BOXED.get(given, given) == BOXED.get(wanted, wanted)
                                      for given, wanted in zip(types, facts.signatures[o]))
            ]
        return Target("symbol", same[0]) if len(same) == 1 else UNKNOWN

    def enclosing_class(self, scope: str | None) -> str | None:
        while scope and scope in self.symbols:
            if self.symbols[scope].kind in ("class", "interface"):
                return scope
            scope = self.symbols[scope].parent
        return None

    # --- calls ----------------------------------------------------------

    def resolve(self, call: Call) -> Target | None:
        file = call.caller.split("::", 1)[0]
        java = self.files[file].language == "java"
        types = [self.argument_type(file, call.caller, a) if java else None for a in call.args]
        return self.resolve_chain(file, call.caller, (*call.receiver, call.name), types)

    def argument_type(self, file: str, scope: str | None, argument: Arg) -> str | None:
        if argument.parts is not None or argument.type:
            return argument.type or "String"
        if argument.name and "." not in argument.name:
            types = self.files[file].types
            while scope:
                if (scope, argument.name) in types:
                    return types[(scope, argument.name)]
                scope = self.symbols[scope].parent
        if argument.call:
            target = self.resolve(argument.call)
            if target and target.kind == "symbol":
                return self.files[self.symbols[target.value].path].returns.get(target.value)
        return None

    def resolve_name(self, file: str, scope: str, dotted: str) -> Target | None:
        return self.resolve_chain(file, scope, tuple(dotted.split(".")))

    def resolve_chain(self, file: str, scope: str, chain: tuple[str, ...], types: Types | None = None) -> Target | None:
        facts = self.files[file]
        first, rest = chain[0], chain[1:]
        owner = self.enclosing_class(scope)
        if first in ("self", "cls", "this"):
            if not owner:
                return UNKNOWN
            if first == "cls" and not rest and types is not None:
                return Target("symbol", owner)  # cls(...) creates an object
            target: Target | None = Target("instance", owner)
        elif first == "cls()" and owner:
            target = Target("instance", owner)
        elif first in ("super", "super()"):
            bases = facts.bases.get(owner or "", [])
            target = self.instance_of(file, bases[0].split("<")[0]) if bases else UNKNOWN
        elif first.startswith("new "):
            target = self.instance_of(file, first[4:])
        elif first == "?":
            return UNKNOWN
        elif first.endswith("()"):
            target = self.result_of(self._first(file, scope, first[:-2], owner, None))
        else:
            target = None
            if facts.language == "python":  # `import a.b` then a.b.f()
                for size in range(len(chain) - 1, 1, -1):
                    if ".".join(chain[:size]) in facts.imports:
                        target = self.resolve_import(file, facts.imports[".".join(chain[:size])])
                        rest = chain[size:]
                        break
            target = self.as_value(target or self._first(file, scope, first, owner, None if rest else types))
        for index, part in enumerate(rest):
            if target is None:
                return None
            called = part.endswith("()")
            target = self.member(target, part.removesuffix("()"), types if index == len(rest) - 1 else None)
            if called and target:
                target = self.result_of(target)
        return target

    def _first(self, file: str, scope: str, name: str, owner: str | None, types: Types | None) -> Target | None:
        found = self.lookup(file, scope, name)
        if found is None and self.files[file].language == "java":
            while owner:  # an unqualified Java call is a method of this or an outer class
                method = self.find_member(owner, name, types)
                if method:
                    return method
                owner = self.enclosing_class(self.symbols[owner].parent)
            for full in self.files[file].static_imports:
                package, _, type_name = full.rpartition(".")
                for home, class_id in self.java_types.get(type_name, []):
                    method = self.find_member(class_id, name, types) if home == package else None
                    if method:
                        return method
        return found

    def result_of(self, target: Target | None) -> Target | None:
        """What calling the target gives back, when that is certain."""
        target = self.callable(target)
        if target and target.kind == "symbol" and self.symbols[target.value].kind == "class":
            return Target("instance", target.value)
        if target and target.kind == "symbol":
            symbol = self.symbols[target.value]
            declared = self.files[symbol.path].returns.get(symbol.id)
            return self.instance_of(symbol.path, declared) if declared else UNKNOWN
        return target if target and target.kind == "external" else UNKNOWN

    # --- constant strings -----------------------------------------------

    def constant(self, file: str, scope: str, expression: str) -> tuple[str, str, Parts] | None:
        """The literal value of `expression`, with the file and scope it was written in."""
        facts = self.files[file]
        if re.fullmatch(r"[\w$]+", expression):
            at: str | None = scope
            while at:
                if (at, expression) in facts.reassigned:
                    return None
                if (at, expression) in facts.strings:
                    return file, at, facts.strings[(at, expression)]
                at = facts.symbols[at].parent if at in facts.symbols else None
            if (facts.module_id, expression) in facts.reassigned:
                return None
            if (facts.module_id, expression) in facts.strings:
                return file, facts.module_id, facts.strings[(facts.module_id, expression)]
            item = facts.imports.get(expression)
            if item and item.name and facts.language != "java":
                find = self.find_python if facts.language == "python" else self.find_js
                path = find(file, item.module)
                if path:
                    name = self.files[path].exports.get(item.name, item.name)
                    if (f"{path}::", name) in self.files[path].strings:
                        return path, f"{path}::", self.files[path].strings[(f"{path}::", name)]
            return None
        if re.fullmatch(r"[\w$.]+", expression):  # settings.API_PREFIX: accept only a unique attribute
            name = expression.rsplit(".", 1)[1]
            found = [
                (f.path, key[0], value)
                for f in self.files.values()
                if f.language == facts.language
                for key, value in f.strings.items()
                if key[1] == name and f.symbols.get(key[0]) and f.symbols[key[0]].kind == "class"
            ]
            return found[0] if len(found) == 1 else None
        return None


def _read_json(content: str) -> dict:
    """Parse JSON that may have comments and trailing commas, as tsconfig files do."""
    pattern = r'("(?:\\.|[^"\\])*")|//[^\n]*|/\*.*?\*/'
    cleaned = re.sub(pattern, lambda m: m.group(1) or "", content, flags=re.DOTALL)
    cleaned = re.sub(r",(\s*[}\]])", r"\1", cleaned)
    try:
        data = json.loads(cleaned)
    except (ValueError, RecursionError):  # damaged, or nested absurdly deep
        return {}
    return data if isinstance(data, dict) else {}
