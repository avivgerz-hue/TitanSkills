#!/usr/bin/env python3
"""Context audit for GrokTitan skills.

Reports what a skill costs to load, by progressive-disclosure level, and flags
context problems: oversized entry points and references, duplicated text across
files, broken links, unreferenced files, and links to planned (unimplemented)
modules.

Token counts are ESTIMATES (characters / 4). They are not provider token counts
and must not be reported as measurements.

Levels:
  L0  frontmatter description (always in the host's skill list)
  L1  SKILL.md body (loaded when the skill activates)
  L2  references a route loads for a profile (from registry.json)
  L3  references loaded on demand (situational)
  L4  scripts/tools executed rather than read (not counted as context)

Usage:
    python3 tools/context_audit.py [skill_dir ...] [--json]
Exit code: 0 no errors (warnings allowed), 1 errors found, 2 usage error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import titan_registry as tr  # noqa: E402
from validate_skills import FrontmatterError, parse_frontmatter  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ENTRY_WORDS_WARN = 1500
REFERENCE_WORDS_WARN = 1200
DUP_MIN_WORDS = 8
LINK_RE = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
PATH_RE = re.compile(r"`((?:references|scripts|assets|data)/[A-Za-z0-9_./-]+)`")
SKIP_DIRS = {"evals", "__pycache__"}


@dataclass
class FileStat:
    path: str
    level: str
    bytes: int
    words: int
    est_tokens: int


@dataclass
class Audit:
    skill: str
    files: list[FileStat] = field(default_factory=list)
    levels: dict[str, dict[str, int]] = field(default_factory=dict)
    profile_load_est_tokens: dict[str, int] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    note: str = "est_tokens = characters/4, an estimate, not a provider measurement"


def est_tokens(text: str) -> int:
    return round(len(text) / 4)


def norm(line: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", re.sub(r"\s+", " ", line.lower())).strip()


def find_refs(text: str) -> tuple[set[str], set[str]]:
    """Return (markdown links, resolved relative to the file;
    backtick paths such as `references/x.md`, resolved from the skill root)."""
    links = {m.group(1) for m in LINK_RE.finditer(text) if "://" not in m.group(1)}
    paths = {m.group(1).rstrip(".") for m in PATH_RE.finditer(text)}
    return links, paths


def prose_sentences(text: str) -> list[str]:
    """Sentences from prose paragraphs (code blocks, tables and headings skipped),
    so reflowed duplicates are still detected."""
    paras, cur, in_code = [], [], False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code = not in_code
            continue
        if in_code or stripped.startswith(("|", "#")) or not stripped:
            if cur:
                paras.append(" ".join(cur))
                cur = []
            continue
        cur.append(stripped.lstrip("-*0123456789. "))
    if cur:
        paras.append(" ".join(cur))
    return [s.strip() for p in paras for s in re.split(r"(?<=[.!?])\s+", p) if s.strip()]


def skill_files(skill_dir: Path) -> list[Path]:
    out = []
    for p in sorted(skill_dir.rglob("*")):
        rel = p.relative_to(skill_dir)
        if p.is_file() and not (set(rel.parts) & SKIP_DIRS):
            out.append(p)
    return out


def classify_levels(skill_dir: Path, reg: dict | None) -> dict[str, str]:
    levels: dict[str, str] = {"SKILL.md": "L1"}
    index_path = Path(skill_dir) / "data" / "reference-index.json"
    if index_path.is_file():  # skill-local selective loading (e.g. titan-design)
        try:
            index = json.loads(index_path.read_text(encoding="utf-8"))
            for mode in index.get("modes", {}).values():
                for ref in mode.get("core", []):
                    levels[ref] = "L2"
                for ref in mode.get("deep", []):
                    levels.setdefault(ref, "L3")
            for facet in index.get("facets", {}).values():
                for ref in facet.get("add", []):
                    levels.setdefault(ref, "L3")
        except (OSError, json.JSONDecodeError, AttributeError, TypeError):
            pass  # validated by the skill's own checks
    if not reg:
        return levels
    for cap in reg["capabilities"]:
        if cap["status"] not in tr.LOADABLE:
            continue
        for ref in home_refs(cap):
            if ref == "SKILL.md":
                continue
            if cap["id"] == "core":
                levels.setdefault(ref, "L3")
            else:
                levels[ref] = "L2"
    return levels


def home_refs(cap: dict) -> list[str]:
    """The capability's references that live in Core's own skill folder."""
    return [path for skill, path in (tr.ref_home(cap, r) for r in cap["references"]) if skill == tr.HOME_SKILL]


def audit(skill_dir: Path) -> Audit:
    skill_dir = Path(skill_dir)
    a = Audit(skill=str(skill_dir))
    entry = skill_dir / "SKILL.md"
    if not entry.is_file():
        a.errors.append("SKILL.md missing")
        return a
    reg = None
    reg_path = skill_dir / "registry.json"
    if reg_path.is_file():
        try:
            reg = tr.load(reg_path)
        except tr.RegistryError as exc:
            a.errors.append(f"registry.json: {exc}")
    levels = classify_levels(skill_dir, reg)

    text = entry.read_text(encoding="utf-8")
    try:
        meta, body = parse_frontmatter(text)
    except FrontmatterError as exc:
        a.errors.append(f"SKILL.md frontmatter: {exc}")
        return a
    desc = str(meta.get("description", ""))
    a.files.append(FileStat("SKILL.md#description", "L0", len(desc.encode()), len(desc.split()), est_tokens(desc)))

    seen_lines: dict[str, str] = {}
    referenced: set[str] = set()
    texts: dict[str, str] = {}
    for p in skill_files(skill_dir):
        rel = p.relative_to(skill_dir).as_posix()
        raw = p.read_bytes()
        if rel == "SKILL.md":
            content = body
            level = "L1"
        else:
            content = raw.decode("utf-8", errors="replace")
            if rel.startswith("scripts/"):
                level = "L4"
            elif rel == "registry.json" or rel.startswith("data/"):
                level = "data"
            else:
                level = levels.get(rel, "unrouted")
        a.files.append(FileStat(rel, level, len(raw), len(content.split()), est_tokens(content)))
        if p.suffix == ".md":
            texts[rel] = content
            if rel == "SKILL.md" and len(content.split()) > ENTRY_WORDS_WARN:
                a.warnings.append(f"SKILL.md body has {len(content.split())} words (> {ENTRY_WORDS_WARN})")
            elif rel != "SKILL.md" and len(content.split()) > REFERENCE_WORDS_WARN:
                a.warnings.append(f"{rel} has {len(content.split())} words (> {REFERENCE_WORDS_WARN}); split it or add a contents list")

    planned = set()
    if reg:
        for cap in reg["capabilities"]:
            planned |= set(cap.get("planned_references", []))
    for rel, content in texts.items():
        base = (skill_dir / rel).parent
        for sentence in prose_sentences(content):
            n = norm(sentence)
            if len(n.split()) < DUP_MIN_WORDS:
                continue
            if n in seen_lines and seen_lines[n] != rel:
                a.warnings.append(f"duplicate text in {seen_lines[n]} and {rel}: '{sentence[:70]}'")
            else:
                seen_lines.setdefault(n, rel)
        links, paths = find_refs(content)
        for ref, target in [(r, base / r) for r in links] + [(r, skill_dir / r) for r in paths]:
            try:
                target_rel = target.resolve().relative_to(skill_dir.resolve()).as_posix()
            except ValueError:
                continue  # outside the skill; validate_skills.py reports these
            if any(target_rel == p or target_rel.startswith(p.rstrip("/") + "/") for p in planned) and not target.exists():
                a.errors.append(f"{rel} links to planned (unimplemented) path {ref}")
            elif not target.exists():
                a.errors.append(f"{rel}: broken reference {ref}")
            else:
                referenced.add(target_rel)

    routed = set(levels)
    for fs in a.files:
        if fs.level in ("unrouted",) and fs.path not in referenced:
            a.warnings.append(f"{fs.path} is neither routed in registry.json nor linked from any file")
        elif fs.level == "unrouted":
            fs.level = "L3"
    if reg:
        for ref in routed:
            if not (skill_dir / ref).exists():
                a.errors.append(f"registry routes {ref} but it does not exist")

    for fs in a.files:
        lv = a.levels.setdefault(fs.level, {"files": 0, "words": 0, "est_tokens": 0})
        lv["files"] += 1
        lv["words"] += fs.words
        lv["est_tokens"] += fs.est_tokens
    if reg:
        by_path = {f.path: f for f in a.files}
        base = by_path["SKILL.md#description"].est_tokens + by_path["SKILL.md"].est_tokens
        for prof in tr.PROFILES:
            total = base
            for cap in reg["capabilities"]:
                if cap["id"] == "core" or cap["status"] not in tr.LOADABLE:
                    continue
                for raw in cap["references"]:
                    skill, path = tr.ref_home(cap, raw)
                    if (skill == tr.HOME_SKILL and path in by_path and path != "SKILL.md"
                            and tr.loads_up_front(cap, raw, prof)):
                        total += by_path[path].est_tokens
            a.profile_load_est_tokens[prof] = total
    return a


def render(a: Audit) -> str:
    lines = [f"Context audit: {a.skill}", f"({a.note})", "", f"{'level':<9}{'words':>7}{'est_tok':>9}  file"]
    for f in sorted(a.files, key=lambda f: (f.level, f.path)):
        lines.append(f"{f.level:<9}{f.words:>7}{f.est_tokens:>9}  {f.path}")
    lines.append("")
    for lv, s in sorted(a.levels.items()):
        lines.append(f"{lv}: {s['files']} files, {s['words']} words, ~{s['est_tokens']} est. tokens")
    if a.profile_load_est_tokens:
        lines.append("Upfront load on activation (L0+L1+profile L2), est. tokens: " +
                     ", ".join(f"{k} ~{v}" for k, v in a.profile_load_est_tokens.items()))
    lines += [f"ERROR {e}" for e in a.errors] + [f"WARN  {w}" for w in a.warnings]
    lines.append("RESULT: " + ("FAIL" if a.errors else "OK") + f" ({len(a.errors)} errors, {len(a.warnings)} warnings)")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit a skill's context cost and hygiene.")
    parser.add_argument("skills", nargs="*", default=[str(ROOT / "skills" / "titan-core")])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    audits = []
    for s in args.skills:
        if not Path(s).is_dir():
            print(f"error: not a directory: {s}", file=sys.stderr)
            return 2
        audits.append(audit(Path(s)))
    if args.json:
        print(json.dumps([asdict(a) for a in audits], indent=2))
    else:
        print("\n\n".join(render(a) for a in audits))
    return 1 if any(a.errors for a in audits) else 0


if __name__ == "__main__":
    sys.exit(main())
