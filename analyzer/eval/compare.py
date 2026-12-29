"""Compare our links with an independent tool's. Usage: compare.py <ours.json> <oracle.json> [--show]"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ours = json.loads(Path(sys.argv[1]).read_text("utf-8"))
oracle = json.loads(Path(sys.argv[2]).read_text("utf-8"))
languages = {f["path"]: f["language"] for f in ours["files"]}
covered = {languages[e["path"]] for e in oracle if e["path"] in languages}

expected = defaultdict(list)
for entry in oracle:
    expected[(entry["path"], entry["line"], entry["name"])].append(entry)
found = defaultdict(list)
for edge in ours["edges"]:
    if edge["kind"] in ("calls", "creates", "renders", "decorates") and languages.get(edge["path"]) in covered:
        found[(edge["path"], edge["line"], edge["how"].split(".")[-1])].append(ours["symbols"][edge["dst"]])


def same(symbol, entry):
    if "target" not in entry or symbol["path"] != entry["target"]:
        return False
    first, last = entry["target_line"], entry.get("target_end", entry["target_line"])
    return first <= symbol["line"] <= last or symbol["line"] <= first <= symbol["end_line"] and symbol["name"] == entry["name"]


right, wrong, unjudged = 0, [], 0
for key, symbols in found.items():
    entries = [e for e in expected.get(key, []) if e["status"] != "unknown"]
    for symbol in symbols:
        if not entries:
            unjudged += 1
        elif any(same(symbol, e) for e in entries):
            right += 1
        else:
            wrong.append((key, symbol["id"], entries[0]))
targets = [(k, e) for k, entries in expected.items() for e in entries if e["status"] == "project" and e["target"] in languages]
missed = [(k, e) for k, e in targets if not any(same(s, e) for s in found.get(k, []))]
judged = right + len(wrong)
print(f"{Path(sys.argv[1]).stem}: precision {right}/{judged} = {right / max(judged, 1):.1%}, "
      f"recall {len(targets) - len(missed)}/{len(targets)} = {1 - len(missed) / max(len(targets), 1):.1%}, not judged {unjudged}")
names = {(languages[s["path"]], s["name"]) for s in ours["symbols"].values() if s["kind"] in ("method", "function")}
maybe = [u for u in ours["unresolved"] if u["reason"] != "external" and languages.get(u["path"]) in covered
         and (languages[u["path"]], u["text"].split(".")[-1]) in names]
print(f"    unresolved calls that share a name with a project function: {len(maybe)} "
      f"(if all were real misses, recall would be {right / max(right + len(maybe) + len(missed), 1):.1%})")
if "--show" in sys.argv:
    for item in wrong[:12]:
        print("  WRONG ", item)
    for (path, line, name), entry in missed[:14]:
        print(f"  MISSED {path}:{line} {name} -> {entry['target']}:{entry['target_line']}")
    print("  possible:", Counter(u["text"] for u in maybe).most_common(9))
    print("  missed names:", Counter(k[2] for k, _ in missed).most_common(12))
