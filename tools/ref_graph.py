#!/usr/bin/env python3
"""Reference graph from existing skill metadata (local, read-only, bounded).

Nodes are SKILL.md files and references; edges are (a) `data/reference-index.json` membership and (b) a
`references/x.md` or `../titan-y/...` path mentioned in a file's text. Nothing here is a second source of
truth: the indexes and the files stay canonical. The graph shows structure, not what a host actually loads.

    python3 tools/ref_graph.py [--root DIR] [--json]

Reports missing targets, orphan reference files (present but in no index and mentioned nowhere), mentions that
cross into another skill, reference cycles, and for each skill the unique reference footprint.
Paths that leave the skills folder are rejected. Exit: 0 clean, 1 problems, 2 usage.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

MAX_FILES = 400
MAX_BYTES = 512 * 1024
MENTION = re.compile(r"(?<![\w/.-])((?:\.\./titan-[a-z]+/|\.\./titan-core/)?references/[A-Za-z0-9_.-]+\.md)")


def build(skills: Path) -> dict:
    skills = skills.resolve()
    folders = sorted(p for p in skills.iterdir() if (p / "SKILL.md").is_file())
    nodes: dict[str, dict] = {}
    for f in folders:
        files = [f / "SKILL.md"] + sorted((f / "references").glob("*.md")) if (f / "references").is_dir() else [f / "SKILL.md"]
        for p in files:
            if len(nodes) >= MAX_FILES:
                break
            if p.is_symlink() or p.stat().st_size > MAX_BYTES:
                continue
            nodes[p.relative_to(skills).as_posix()] = {"skill": f.name, "path": p, "indexed": False, "mentions": []}
    problems: list[str] = []
    indexed: dict[str, set[str]] = {}
    for f in folders:
        idx = f / "data" / "reference-index.json"
        if not idx.is_file():
            continue
        try:
            data = json.loads(idx.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            problems.append(f"{f.name}: reference-index.json is not valid JSON ({exc})")
            continue
        refs: set[str] = set()
        for m in data.get("modes", {}).values():
            for k in ("core", "deep", "apex"):
                refs.update(m.get(k, []))
        for fa in data.get("facets", {}).values():
            refs.update(fa.get("add", []))
        indexed[f.name] = refs
        for r in sorted(refs):
            key = f"{f.name}/{r}"
            if key in nodes:
                nodes[key]["indexed"] = True
            else:
                problems.append(f"{f.name}: index names {r}, which does not exist")
    cross, mentions_to = [], {}
    for key, n in nodes.items():
        text = n["path"].read_text(encoding="utf-8", errors="replace")
        for m in MENTION.findall(text):
            if m.startswith("../"):
                resolved = (skills / n["skill"] / m).resolve()
                target = resolved.relative_to(skills).as_posix() if resolved.is_relative_to(skills) else None
                if target is None:
                    problems.append(f"{key}: mention {m} leaves the skills folder")
                    continue
            else:
                target = f"{n['skill']}/{m}"
            n["mentions"].append(target)
            mentions_to.setdefault(target, set()).add(key)
            if target.split("/")[0] != n["skill"]:
                cross.append({"from": key, "to": target})
            if target not in nodes:
                problems.append(f"{key}: mentions {m}, which does not exist")
    orphans = [k for k, n in nodes.items() if k.endswith(".md") and "/references/" in k and not n["indexed"] and k not in mentions_to]
    cycles = []
    for a, n in nodes.items():
        for b in n["mentions"]:
            if b in nodes and a in nodes[b]["mentions"] and a < b and "/references/" in a and "/references/" in b:
                cycles.append([a, b])
    footprint = {}
    for f in folders:
        refs = [k for k in nodes if k.startswith(f.name + "/references/")]
        footprint[f.name] = {"references": len(refs), "indexed": sum(1 for k in refs if nodes[k]["indexed"])}
    return {"nodes": len(nodes), "problems": problems, "orphans": orphans, "cross_skill_mentions": cross,
            "mutual_mentions": cycles, "by_skill": footprint,
            "note": "Structure from files and indexes only; not what a host loads."}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Reference graph from skill metadata.")
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--json", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    skills = Path(a.root) / "skills"
    if not skills.is_dir():
        print(f"error: no skills folder under {a.root}", file=sys.stderr)
        return 2
    g = build(skills)
    bad = g["problems"] or g["orphans"]
    if a.json:
        print(json.dumps(g, indent=2))
    else:
        print(f"{g['nodes']} files; {len(g['problems'])} problems, {len(g['orphans'])} orphans, "
              f"{len(g['cross_skill_mentions'])} cross-skill mentions, {len(g['mutual_mentions'])} mutual mentions")
        for p in g["problems"] + [f"orphan reference: {o}" for o in g["orphans"]]:
            print(f"  - {p}")
        for c in g["cross_skill_mentions"]:
            print(f"  cross-skill: {c['from']} -> {c['to']}")
        print(g["note"])
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
