"""Ask Jedi, an independent tool, where every call in a Python project leads."""

import ast
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import jedi


def check(job):
    root, path = job
    source = Path(root, path).read_text("utf-8")
    script = jedi.Script(source, path=Path(root, path), project=jedi.Project(root, sys_path=[root, f"{root}/backend"]))
    found = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call) or not isinstance(node.func, (ast.Name, ast.Attribute)):
            continue
        name = node.func.id if isinstance(node.func, ast.Name) else node.func.attr
        at = (node.func.lineno, node.func.col_offset) if isinstance(node.func, ast.Name) else (
            node.func.end_lineno, node.func.end_col_offset - len(name))
        entry = {"path": path, "line": node.lineno, "name": name, "status": "unknown"}
        try:
            targets = script.goto(*at, follow_imports=True)
        except Exception:  # noqa: BLE001 - Jedi can fail in many ways; the call then counts as unknown
            targets = []
        for target in targets:
            where = Path(target.module_path) if target.module_path else None
            inside = where and where.is_relative_to(root) and "site-packages" not in where.parts
            if inside and target.type in ("function", "class"):
                entry |= {"status": "project", "target": where.relative_to(root).as_posix(), "target_line": target.line}
                break
            if not inside:
                entry["status"] = "external"
        found.append(entry)
    return found


if __name__ == "__main__":
    root, ours, out = sys.argv[1:]
    files = [f["path"] for f in json.loads(Path(ours).read_text("utf-8"))["files"] if f["language"] == "python"]
    with ProcessPoolExecutor(3) as pool:
        results = [e for part in pool.map(check, [(str(Path(root).resolve()), f) for f in files]) for e in part]
    Path(out).write_text(json.dumps(results), encoding="utf-8")
