"""Check the "which functions call this?" answer keys of Python projects with Python's own parser.

Usage: check_callers.py <project folder> <questions.json> [<project folder> <questions.json> ...]
Write questions.json with `codetrace quiz <project> --json questions.json`. This shares no code with the analyzer.
"""

from __future__ import annotations

import ast
import json
import re
import sys
import warnings
from pathlib import Path

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


def parse_all(root: Path) -> dict[str, ast.Module]:
    trees = {}
    for path in root.rglob("*.py"):
        try:
            trees[path.relative_to(root).as_posix()] = ast.parse(path.read_text("utf-8", "replace"))
        except SyntaxError:
            print(f"cannot read {path}")
    return trees


def find(trees: dict[str, ast.Module], label: str) -> list[tuple[ast.AST, ast.Module]]:
    """The functions an option such as "`User.save` in models.py" can mean, each with its file."""
    names, ending = re.fullmatch(r"`(.+)` in (.+)", label).groups()
    found = []
    for path, tree in trees.items():
        if path == ending or path.endswith("/" + ending):
            nodes: list[ast.AST] = [tree]
            for name in names.split("."):
                nodes = [n for outer in nodes for n in ast.walk(outer) if isinstance(n, FUNCTIONS) and n.name == name]
            found += [(node, tree) for node in nodes]
    return found


def calls(node: ast.AST, tree: ast.Module, target: str) -> bool:
    known_as = {target} | {
        a.asname for i in ast.walk(tree) if isinstance(i, ast.ImportFrom) for a in i.names if a.name == target and a.asname}
    return any(isinstance(c, ast.Call) and {getattr(c.func, "id", None), getattr(c.func, "attr", None)} & known_as
               for c in ast.walk(node))


def main(arguments: list[str]) -> int:
    questions = options = wrong = 0
    for root, file in zip(arguments[::2], arguments[1::2], strict=True):
        trees = parse_all(Path(root))
        for question in json.loads(Path(file).read_text("utf-8")):
            target = re.search(r"parameter to `([^`]+)` in \S+\.py\. ", question["prompt"])
            if question["kind"] != "callers" or not target:
                continue
            questions += 1
            for position, label in enumerate(question["options"]):
                options += 1
                found = find(trees, label)
                really = any(calls(node, tree, target.group(1).split(".")[-1]) for node, tree in found)
                if not found or really != (position in question["answer"]):
                    wrong += 1
                    print(f"{root} {question['id']}: {label} -> {target.group(1)}, key says {position in question['answer']}")
    print(f"{questions} questions, {options} options, {wrong} disagree")
    return bool(wrong)


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    sys.exit(main(sys.argv[1:]))
