"""Run the whole analysis on a folder."""

from __future__ import annotations

import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from .database import Database
from .discover import discover, is_test
from .facts import FileFacts
from .languages import extract
from .model import EXACT, Edge, Project, Unresolved
from .redact import redact
from .resolve import Resolver
from .web import Web


@dataclass
class Workspace:
    """An analyzed project together with its source, for anything that has to look at the code again."""

    project: Project
    files: dict[str, FileFacts]
    configs: dict[str, str]
    sources: dict[str, bytes]
    resolver: Resolver
    understood: set[tuple[str, str]]  # (caller, text) of calls known to be database operations
    notes: dict[str, str] = field(default_factory=dict)  # README and the like
    tools: list[str] = field(default_factory=list)  # names of files such as Dockerfile
    texts: dict[str, str] = field(default_factory=dict)  # other Markdown files
    packed: dict[str, bytes] = field(default_factory=dict)  # slides and Word documents, not opened yet
    _lines: dict[str, list[str]] = field(default_factory=dict)
    _safe: dict[str, list[str]] = field(default_factory=dict)

    def lines(self, path: str) -> list[str]:
        """Split only where the parser does, so line numbers always agree."""
        if path not in self._lines:
            text = self.sources[path].decode("utf-8", "replace")
            self._lines[path] = [line.removesuffix("\r") for line in text.split("\n")]
        return self._lines[path]

    def safe_lines(self, path: str) -> list[str]:
        """The same lines without secrets, for everything that is shown or sent."""
        if path not in self._safe:
            self._safe[path] = redact("\n".join(self.lines(path)))[0].split("\n")
        return self._safe[path]

    def with_change(self, path: str, text: str) -> Workspace:
        """The same project with one file edited. Nothing on disk changes."""
        source = text.encode()
        files = {**self.files, **_read({path: source}, [])}
        return _connect(files, self.configs, {**self.sources, path: source}, self.project.skipped)


def open_workspace(root: Path | str) -> Workspace:
    found = discover(Path(root))
    space = read_workspace(found.sources, found.configs, found.skipped)
    space.notes = found.notes
    space.tools = found.tools
    space.texts, space.packed = found.texts, found.packed
    return space


def read_workspace(
    sources: dict[str, bytes], configs: dict[str, str] | None = None, skipped: list[dict] | None = None
) -> Workspace:
    skipped = list(skipped or [])
    return _connect(_read(sources, skipped), configs or {}, sources, skipped)


def analyze_directory(root: Path | str) -> Project:
    return open_workspace(root).project


def analyze_sources(sources: dict[str, bytes], configs: dict[str, str] | None = None) -> Project:
    return read_workspace(sources, configs).project


def _read(sources: dict[str, bytes], skipped: list[dict]) -> dict[str, FileFacts]:
    files: dict[str, FileFacts] = {}
    limit = sys.getrecursionlimit()
    sys.setrecursionlimit(max(limit, 8000))  # deeply nested expressions
    try:
        for path, source in sources.items():
            try:
                files[path] = extract(path, source)
            except RecursionError:
                skipped.append({"path": path, "reason": "nested too deeply to parse"})
            except Exception:  # noqa: BLE001 - one strange file must not stop the whole project
                skipped.append({"path": path, "reason": "could not be read"})
    finally:
        sys.setrecursionlimit(limit)
    return files


def _connect(files: dict[str, FileFacts], configs: dict[str, str], sources: dict[str, bytes], skipped: list[dict]) -> Workspace:
    project = Project(skipped=skipped)
    resolver = Resolver(files, configs)
    web = Web(resolver)
    web.run()
    database = Database(resolver)
    database.run()

    edges = {(e.src, e.dst, e.kind, e.line): e for e in (*_call_edges(resolver, project), *web.edges)}
    project.edges = [*edges.values(), *_implementations(resolver, edges.values())]
    project.symbols = {sid: s for sid, s in resolver.symbols.items()}
    project.routes, project.http_calls, project.db_ops = web.routes, web.http_calls, database.ops
    project.files = [
        {
            "path": path,
            "language": facts.language,
            "lines": facts.symbols[facts.module_id].end_line,
            "test": is_test(path),
            "syntax_errors": facts.has_syntax_errors,
        }
        for path, facts in files.items()
    ]
    return Workspace(project, files, configs, sources, resolver, database.understood)


def _call_edges(resolver: Resolver, project: Project) -> list[Edge]:
    edges = []
    for facts in resolver.files.values():
        for call in facts.calls:
            target = resolver.resolve(call)
            target = resolver.callable(target)
            if target and target.kind == "symbol":
                symbol = resolver.symbols[target.value]
                if symbol.kind == "class" and call.kind == "calls":
                    kind = "creates"
                else:
                    kind = call.kind
                edges.append(Edge(call.caller, target.value, kind, facts.path, call.line, EXACT, call.text))
                continue
            if target and target.kind == "external":
                reason = "external"
            elif target is None:
                reason = "not-found"
            else:
                reason = "unknown-receiver"
            project.unresolved.append(Unresolved(call.caller, call.text, facts.path, call.line, reason))
        for fid, types in facts.param_types.items():  # FastAPI: `user: CurrentUser`, an alias for Depends(...)
            for name, line in types:
                target = resolver.resolve_name(facts.path, facts.module_id, name)
                if target and target.kind == "symbol" and resolver.symbols[target.value].kind == "variable":
                    edges.append(Edge(fid, target.value, "depends", facts.path, line, EXACT, name))
    return edges


def _implementations(resolver: Resolver, edges) -> list[Edge]:
    """Link interface methods that are called to the methods that implement them."""
    implementers: dict[str, list[str]] = defaultdict(list)
    for facts in resolver.files.values():
        for class_id, bases in facts.bases.items():
            for base in bases:
                owner = resolver.instance_of(facts.path, base.split("<")[0])
                if owner.kind == "instance" and resolver.symbols[owner.value].kind == "interface":
                    implementers[owner.value].append(class_id)
    found = []
    for target in {e.dst for e in edges}:
        symbol = resolver.symbols.get(target)
        for class_id in implementers.get(symbol.parent, []) if symbol and symbol.parent else []:
            method = f"{class_id}.{target[len(symbol.parent) + 1:]}"
            if method in resolver.symbols:
                line = resolver.symbols[method].line
                found.append(Edge(target, method, "implements", resolver.symbols[method].path, line, EXACT, "implements"))
    return found
