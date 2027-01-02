"""Choose which files are the user's own source code."""

from __future__ import annotations

import os
import re
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from .languages import EXTRACTORS

IGNORED_FOLDERS = {
    ".git", "node_modules", "bower_components", "vendor", "dist", "build", "out", "target", ".next", ".nuxt",
    ".venv", "venv", "env", "site-packages", "__pycache__", ".tox", ".mypy_cache", ".pytest_cache", "coverage",
    ".idea", ".vscode", ".gradle", ".turbo", ".cache", "storybook-static", ".yarn",
}
CONFIGS = re.compile(r"^(package\.json|[tj]sconfig(\.[\w-]+)?\.json)$")
SPRING_CONFIG = re.compile(r"^(application|bootstrap)(-[\w.-]+)?\.(properties|ya?ml)$")
SPRING_PATHS = {"server.servlet.contextpath": 0, "server.contextpath": 0, "spring.webflux.basepath": 0,
                "spring.mvc.servlet.path": 1}
OTHER_CODE = {
    ".go", ".rs", ".rb", ".php", ".cs", ".cpp", ".cc", ".c", ".kt", ".swift", ".scala", ".dart", ".vue", ".svelte",
    ".ex", ".lua", ".r", ".ipynb",
}
TEST = re.compile(r"(^|/)(tests?|__tests__|__mocks__|spec|e2e|cypress)/|(^|/)(test_[^/]+|[^/]+_test|conftest)\.py$"
                  r"|\.(test|spec)\.[cm]?[jt]sx?$|(^|/)src/test/|Tests?\.java$")
MAX_BYTES = 1_000_000
# What a project says about itself. Only for reading, never to analyze.
NOTES = re.compile(r"^(readme(\.(md|rst|txt))?|index\.html)$", re.IGNORECASE)
# Other texts of the author, and slides or Word documents, which many students add. Only for reading too.
TEXTS = re.compile(r"\.(?:md|markdown)$", re.IGNORECASE)
PACKED = re.compile(r"^[^~.].*\.(?:pptx|docx)$", re.IGNORECASE)  # `~$name` is a lock file of Office
LEGAL = re.compile(r"^(?:license|licence|changelog|code_of_conduct|contributing|security|agents|claude)\b", re.IGNORECASE)
MOST_TEXTS, MOST_PACKED = 12, 4
MOST_PACKED_BYTES = 20_000_000
# Files that build, test or release a project. Only their names are used, never what stands in them.
TOOLS = re.compile(r"(?:^|/)(?:[\w.-]*Dockerfile[\w.-]*|(?:docker-)?compose[\w.-]*\.ya?ml|vercel\.json|netlify\.toml|Procfile|render\.yaml|fly\.toml|railway\.(?:json|toml)"
                   r"|Jenkinsfile|\.gitlab-ci\.yml|\.travis\.yml|\.env(?:\.(?:local|production|development))?)$|(?:^|/)\.(?:github/workflows|circleci)/[\w.-]+\.ya?ml$")
MOST_TOOLS = 50
# The parts of shadcn/ui. A command copies them into a project, so nobody has to defend them line by line.
READY_MADE = frozenset("""
    accordion alert alert-dialog aspect-ratio avatar badge breadcrumb button button-group calendar card carousel chart checkbox collapsible
    combobox command context-menu data-table date-picker dialog drawer dropdown-menu empty field form hover-card icons input input-group
    input-otp item kbd label menubar native-select navigation-menu pagination popover progress radio-group resizable scroll-area select
    separator sheet sidebar skeleton slider sonner spinner switch table tabs textarea toast toaster toggle toggle-group tooltip typography
    use-mobile use-toast
""".split())  # noqa: SIM905


@dataclass
class Discovered:
    sources: dict[str, bytes] = field(default_factory=dict)
    configs: dict[str, str] = field(default_factory=dict)
    skipped: list[dict] = field(default_factory=list)
    notes: dict[str, str] = field(default_factory=dict)
    tools: list[str] = field(default_factory=list)
    texts: dict[str, str] = field(default_factory=dict)
    packed: dict[str, bytes] = field(default_factory=dict)


def discover(root: Path) -> Discovered:
    found = Discovered()
    for folder, subfolders, names in os.walk(root, followlinks=False):
        # A folder holding pyvenv.cfg is a virtual environment, whatever it is called.
        subfolders[:] = sorted(
            d for d in subfolders
            if d not in IGNORED_FOLDERS and not os.path.exists(os.path.join(folder, d, "pyvenv.cfg"))
        )
        for name in sorted(names):
            full = Path(folder, name)
            path = full.relative_to(root).as_posix()
            suffix = full.suffix.lower()
            if full.is_symlink():
                continue
            if TOOLS.search(path) and len(found.tools) < MOST_TOOLS:
                found.tools.append(path)
            if CONFIGS.match(name):
                if full.stat().st_size <= MAX_BYTES:
                    found.configs[path] = full.read_text("utf-8", "replace")
            elif SPRING_CONFIG.match(name):
                if full.stat().st_size <= MAX_BYTES:
                    # These files often hold passwords, so nothing but the path is kept.
                    prefix = spring_prefix(full.read_text("utf-8", "replace"), suffix == ".properties")
                    if prefix.strip("/"):
                        found.configs[path] = prefix
            elif NOTES.match(name):
                if full.stat().st_size <= MAX_BYTES:
                    found.notes[path] = full.read_text("utf-8", "replace")
            elif TEXTS.search(name):
                if full.stat().st_size <= MAX_BYTES and len(found.texts) < MOST_TEXTS and not LEGAL.match(name):
                    found.texts[path] = full.read_text("utf-8", "replace")
            elif PACKED.match(name):
                if full.stat().st_size <= MOST_PACKED_BYTES and len(found.packed) < MOST_PACKED:
                    found.packed[path] = full.read_bytes()
            elif suffix in OTHER_CODE:
                found.skipped.append({"path": path, "reason": "language not supported yet"})
            elif suffix in EXTRACTORS:
                reason = _skip_reason(full, name)
                if reason:
                    found.skipped.append({"path": path, "reason": reason})
                else:
                    found.sources[path] = full.read_bytes()
    return found


def spring_prefix(text: str, properties: bool) -> str:
    """The path that Spring puts in front of every route, from `server.servlet.context-path` and the like."""
    parts = {0: "", 1: ""}
    outer: list[tuple[int, str]] = []  # YAML: the keys around a line, with their indents
    for line in text.splitlines():
        pair = re.match(r"(\s*)([\w.-]+)\s*[=:]\s*(.*)$" if properties else r"(\s*)[\"']?([\w.-]+)[\"']?\s*:(?:\s+(.*))?$", line)
        if not pair:
            continue
        indent, key, value = len(pair.group(1)), pair.group(2), re.sub(r"(^|\s)#.*$", "", pair.group(3) or "").strip()
        if not properties:
            outer = [(i, k) for i, k in outer if i < indent] + [(indent, key)]
            key = ".".join(k for _, k in outer)
        place = SPRING_PATHS.get(key.replace("-", "").lower())
        if place is not None:
            parts[place] = value.strip("\"'").strip("/")
    return "/" + "/".join(p for p in parts.values() if p)


def _skip_reason(full: Path, name: str) -> str | None:
    size = full.stat().st_size
    if name.endswith(".d.ts"):
        return "type declarations only"
    if size > MAX_BYTES:
        return "file is very large"
    if ".min." in name:
        return "minified"
    if size > 20_000:
        with open(full, "rb") as handle:
            if handle.read(20_000).count(b"\n") < 40:
                return "minified"
    return None


def is_test(path: str) -> bool:
    return bool(TEST.search(path))


def ready_made(paths: Iterable[str]) -> set[str]:
    """Files that shadcn/ui copied into the project: at least three of its parts, in a folder called `ui`."""
    folders: dict[str, set[str]] = defaultdict(set)
    hooks = set()
    for path in paths:
        folder, _, name = path.rpartition("/")
        stem = re.sub(r"\.[jt]sx?$", "", name)
        if stem in READY_MADE and stem != name:
            if folder.rpartition("/")[2] == "ui":
                folders[folder].add(path)
            elif stem.startswith("use-"):
                hooks.add(path)
    found = {path for files in folders.values() if len(files) >= 3 for path in files}
    return found | hooks if found else set()
