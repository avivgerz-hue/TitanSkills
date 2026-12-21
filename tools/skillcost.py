#!/usr/bin/env python3
"""skillcost: estimate the context cost and hygiene of any folder of Agent Skills.

Standalone and standard library only (Python 3.11+). Copy this one file anywhere.
Local only: it reads files, never executes them, opens no network connection and
writes nothing unless you redirect the output.

For every folder that contains a SKILL.md it reports:

* estimated context cost, as characters / 4. This is an ESTIMATE, not a count
  from any model's tokenizer, and it varies by model and language.
  - description: the frontmatter description (hosts list it for every skill)
  - body: the SKILL.md text after the frontmatter (read when the skill activates)
  - activation: description + body
  - linked: Markdown files the SKILL.md links to directly (read only if the agent
    follows the link, so this is an upper bound for one level of references)
* SKILL.md body word count against a budget (default 2000 words; adjust it with
  --max-words, the number is a house policy and not part of the specification)
* broken relative references (Markdown links and backticked references/, scripts/,
  assets/ paths that do not exist)
* frontmatter problems (missing or malformed frontmatter, missing name or
  description, name that differs from its folder, length limits of the published
  Agent Skills specification)

Usage:
    python skillcost.py PATH [PATH ...] [--top N] [--max-words N]
                        [--json | --markdown] [--fail-on error|warning]

Exit code: 0 normally; 1 when --fail-on matches a finding; 2 on usage errors.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

VERSION = "0.1.0"
ESTIMATE_NOTE = "tokens are estimated as characters / 4; they are not a model tokenizer count"
DEFAULT_MAX_WORDS = 2000
MAX_NAME = 64
MAX_DESCRIPTION = 1024
MAX_FILE_BYTES = 2_000_000  # larger files are not read; reported instead
MAX_SKILLS = 5000
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".hg", ".svn"}
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
PATH_RE = re.compile(r"`((?:references|scripts|assets)/[A-Za-z0-9_./-]+)`")
SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")


class FrontmatterError(ValueError):
    """Frontmatter is missing or cannot be read."""


@dataclass
class SkillCost:
    path: str
    name: str = ""
    description_tokens: int = 0
    body_tokens: int = 0
    activation_tokens: int = 0
    linked_tokens: int = 0
    body_words: int = 0
    body_lines: int = 0
    linked_files: int = 0
    over_budget: bool = False
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def est_tokens(text: str) -> int:
    return round(len(text) / 4)


def _unquote(raw: str) -> str:
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
        inner = raw[1:-1]
        return inner.replace("''", "'") if raw[0] == "'" else inner.replace('\\"', '"')
    if " #" in raw:
        raw = raw.split(" #", 1)[0].rstrip()
    return raw


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Return (top-level scalar fields, body). Handles scalars, quoted strings and
    `|` / `>` block scalars; nested maps and lists are kept as empty-string keys."""
    text = text.lstrip("\ufeff")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise FrontmatterError("SKILL.md does not start with '---' frontmatter")
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        raise FrontmatterError("frontmatter is not closed with '---'")
    meta: dict[str, str] = {}
    i = 1
    while i < end:
        line = lines[i]
        i += 1
        if not line.strip() or line.lstrip().startswith("#") or line[0] in " \t":
            continue
        if ":" not in line:
            raise FrontmatterError(f"cannot read frontmatter line: {line[:60]!r}")
        key, rest = line.split(":", 1)
        key, rest = key.strip(), rest.strip()
        if rest and rest[0] in "|>":
            block = []
            while i < end and (not lines[i].strip() or lines[i][0] in " \t"):
                block.append(lines[i].strip())
                i += 1
            joiner = "\n" if rest[0] == "|" else " "
            meta[key] = joiner.join(b for b in block).strip()
        elif not rest:
            # either an empty value or a nested map/list; fold continuation text in
            block = []
            while i < end and lines[i][:1] in (" ", "\t"):
                block.append(lines[i].strip())
                i += 1
            meta[key] = " ".join(block)
        else:
            meta[key] = _unquote(rest)
    return meta, "\n".join(lines[end + 1:])


def read_text(path: Path) -> str | None:
    """Read a regular file as text; None for links, oversized or unreadable files."""
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_FILE_BYTES:
            return None
        return path.read_bytes().decode("utf-8", errors="replace")
    except OSError:
        return None


def strip_code_fences(text: str) -> str:
    out, in_code = [], False
    for line in text.splitlines():
        if line.strip().startswith(("```", "~~~")):
            in_code = not in_code
            continue
        if not in_code:
            out.append(line)
    return "\n".join(out)


def find_refs(body: str) -> list[str]:
    """Relative references in prose (fenced code is skipped, URLs and anchors ignored)."""
    prose = strip_code_fences(body)
    refs: list[str] = []
    for m in LINK_RE.finditer(prose):
        target = m.group(1).split("#", 1)[0].split("?", 1)[0]
        looks_like_path = "/" in target or "." in target  # bare words such as (url) are placeholders
        if (target and looks_like_path and not SCHEME_RE.match(target)
                and not target.startswith(("/", "~", "$", "{")) and not re.search(r"[<>{}*]", target)):
            refs.append(target)
    refs += [m.group(1).rstrip(".") for m in PATH_RE.finditer(prose)]
    seen: set[str] = set()
    return [r for r in refs if not (r in seen or seen.add(r))]


def discover(root: Path) -> list[Path]:
    """Folders under root that contain a SKILL.md (symlinked folders are not followed)."""
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        if "SKILL.md" in filenames:
            found.append(Path(dirpath))
            if len(found) >= MAX_SKILLS:
                break
    return found


def audit_skill(skill_dir: Path, root: Path, max_words: int) -> SkillCost:
    try:
        rel = skill_dir.relative_to(root).as_posix() or "."
    except ValueError:
        rel = str(skill_dir)
    cost = SkillCost(path=rel if rel != "." else skill_dir.name)
    text = read_text(skill_dir / "SKILL.md")
    if text is None:
        cost.errors.append("SKILL.md could not be read (link, unreadable or over 2 MB)")
        return cost
    try:
        meta, body = parse_frontmatter(text)
    except FrontmatterError as exc:
        cost.errors.append(f"frontmatter: {exc}")
        meta, body = {}, text
    name = meta.get("name", "")
    desc = meta.get("description", "")
    cost.name = name
    if meta:
        if not name:
            cost.errors.append("frontmatter: missing name")
        else:
            if len(name) > MAX_NAME:
                cost.errors.append(f"frontmatter: name is {len(name)} characters (spec limit {MAX_NAME})")
            if not NAME_RE.match(name):
                cost.warnings.append("frontmatter: name is not lowercase letters, digits and single hyphens")
            if name != skill_dir.name:
                cost.warnings.append(f"frontmatter: name '{name}' differs from folder '{skill_dir.name}'")
        if not desc.strip():
            cost.errors.append("frontmatter: missing description")
        elif len(desc) > MAX_DESCRIPTION:
            cost.errors.append(f"frontmatter: description is {len(desc)} characters (spec limit {MAX_DESCRIPTION})")
    cost.description_tokens = est_tokens(desc)
    cost.body_tokens = est_tokens(body)
    cost.activation_tokens = cost.description_tokens + cost.body_tokens
    cost.body_words = len(body.split())
    cost.body_lines = len(body.splitlines())
    cost.over_budget = cost.body_words > max_words
    if cost.over_budget:
        cost.warnings.append(f"SKILL.md body has {cost.body_words} words (budget {max_words})")

    skill_root = skill_dir.resolve()
    linked: set[Path] = set()
    for ref in find_refs(body):
        target = (skill_dir / ref)
        try:
            resolved = target.resolve()
        except (OSError, RuntimeError):
            cost.errors.append(f"unresolvable reference {ref}")
            continue
        if not target.exists():
            cost.errors.append(f"broken reference {ref}")
        elif skill_root not in resolved.parents and resolved != skill_root:
            cost.warnings.append(f"reference leaves the skill folder: {ref}")
        elif resolved.is_file() and resolved.suffix.lower() in {".md", ".txt"}:
            linked.add(resolved)
    for path in sorted(linked):
        if path.name == "SKILL.md" and path.parent == skill_root:
            continue
        content = read_text(path)
        if content is not None:
            cost.linked_tokens += est_tokens(content)
            cost.linked_files += 1
    return cost


def audit_roots(paths: list[Path], max_words: int) -> list[SkillCost]:
    results: list[SkillCost] = []
    for root in paths:
        for skill_dir in discover(root):
            results.append(audit_skill(skill_dir, root, max_words))
    return results


def ranked(results: list[SkillCost]) -> list[SkillCost]:
    return sorted(results, key=lambda c: (-c.activation_tokens, c.path))


def summary(results: list[SkillCost], max_words: int) -> dict:
    acts = sorted(c.activation_tokens for c in results)
    n = len(acts)
    median = (acts[n // 2] if n % 2 else (acts[n // 2 - 1] + acts[n // 2]) / 2) if n else 0
    return {
        "skills": n,
        "total_description_est_tokens": sum(c.description_tokens for c in results),
        "total_activation_est_tokens": sum(acts),
        "median_activation_est_tokens": median,
        "max_activation_est_tokens": acts[-1] if n else 0,
        "over_word_budget": sum(c.over_budget for c in results),
        "word_budget": max_words,
        "skills_with_errors": sum(bool(c.errors) for c in results),
        "skills_with_warnings": sum(bool(c.warnings) for c in results),
        "broken_references": sum(e.startswith(("broken reference", "unresolvable")) for c in results for e in c.errors),
        "note": ESTIMATE_NOTE,
    }


def report_dict(results: list[SkillCost], max_words: int) -> dict:
    return {"tool": "skillcost", "version": VERSION, "summary": summary(results, max_words),
            "skills": [asdict(c) for c in ranked(results)]}


def render_text(results: list[SkillCost], max_words: int, top: int | None) -> str:
    rows = ranked(results)
    shown = rows[:top] if top else rows
    s = summary(results, max_words)
    width = max([len(c.path) for c in shown] + [5])
    lines = [f"skillcost {VERSION}: {s['skills']} skills ({ESTIMATE_NOTE})", "",
             f"{'skill':<{width}} {'desc':>6} {'body':>7} {'active':>7} {'linked':>7} {'words':>6}  problems"]
    for c in shown:
        flags = f"{len(c.errors)}E {len(c.warnings)}W" if c.errors or c.warnings else "-"
        lines.append(f"{c.path:<{width}} {c.description_tokens:>6} {c.body_tokens:>7} "
                     f"{c.activation_tokens:>7} {c.linked_tokens:>7} {c.body_words:>6}  {flags}")
    if len(shown) < len(rows):
        lines.append(f"... {len(rows) - len(shown)} more (omit --top to list all)")
    lines += ["", "columns: est. tokens for description, body, activation (desc+body) and directly linked "
              "text files; words = SKILL.md body words.",
              f"total activation ~{s['total_activation_est_tokens']} est. tokens; median ~{s['median_activation_est_tokens']:g}; "
              f"largest ~{s['max_activation_est_tokens']}; {s['over_word_budget']} over the {max_words}-word budget; "
              f"{s['broken_references']} broken references."]
    problems = [(c.path, m, "ERROR") for c in rows for m in c.errors] + \
               [(c.path, m, "WARN ") for c in rows for m in c.warnings]
    if problems:
        lines += ["", "findings:"] + [f"  {sev} {p}: {m}" for p, m, sev in problems[:200]]
        if len(problems) > 200:
            lines.append(f"  ... {len(problems) - 200} more (use --json for all)")
    return "\n".join(lines)


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def render_markdown(results: list[SkillCost], max_words: int, top: int | None) -> str:
    rows = ranked(results)
    shown = rows[:top] if top else rows
    s = summary(results, max_words)
    out = [f"## skillcost report", "",
           f"{s['skills']} skills audited. Token figures are **estimates** (characters / 4), not tokenizer counts.", "",
           f"- total activation (description + body): ~{s['total_activation_est_tokens']} est. tokens",
           f"- median per skill: ~{s['median_activation_est_tokens']:g}; largest: ~{s['max_activation_est_tokens']}",
           f"- over the {max_words}-word SKILL.md budget: {s['over_word_budget']}",
           f"- broken relative references: {s['broken_references']}",
           f"- skills with errors: {s['skills_with_errors']}; with warnings: {s['skills_with_warnings']}", "",
           "| Skill | Description | Body | Activation | Linked | Body words | Problems |",
           "|---|---:|---:|---:|---:|---:|---|"]
    for c in shown:
        flags = f"{len(c.errors)} errors, {len(c.warnings)} warnings" if c.errors or c.warnings else "none"
        out.append(f"| {_cell(c.path)} | {c.description_tokens} | {c.body_tokens} | {c.activation_tokens} "
                   f"| {c.linked_tokens} | {c.body_words} | {flags} |")
    if len(shown) < len(rows):
        out.append(f"\n{len(rows) - len(shown)} more skills not shown.")
    out += ["", "Linked = Markdown or text files the SKILL.md links to directly; an agent reads them only if it follows the link."]
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="skillcost", description="Estimate context cost and hygiene of Agent Skills folders. "
                                "Local only; token figures are characters/4 estimates.")
    p.add_argument("paths", nargs="+", help="folder(s) containing skills (each with a SKILL.md)")
    p.add_argument("--top", type=int, metavar="N", help="show only the N most expensive skills")
    p.add_argument("--max-words", type=int, default=DEFAULT_MAX_WORDS, help=f"SKILL.md body word budget (default {DEFAULT_MAX_WORDS})")
    fmt = p.add_mutually_exclusive_group()
    fmt.add_argument("--json", action="store_true", help="machine-readable output")
    fmt.add_argument("--markdown", action="store_true", help="Markdown summary table")
    p.add_argument("--fail-on", choices=["error", "warning"], help="exit 1 when a finding of this level or worse exists")
    args = p.parse_args(argv)
    roots = [Path(x) for x in args.paths]
    for r in roots:
        if not r.is_dir():
            print(f"error: not a directory: {r}", file=sys.stderr)
            return 2
    if args.max_words < 1 or (args.top is not None and args.top < 1):
        print("error: --max-words and --top must be positive", file=sys.stderr)
        return 2
    results = audit_roots(roots, args.max_words)
    if not results:
        print("no SKILL.md found under the given paths", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report_dict(results, args.max_words), indent=2))
    elif args.markdown:
        print(render_markdown(results, args.max_words, args.top))
    else:
        print(render_text(results, args.max_words, args.top))
    if args.fail_on == "error" and any(c.errors for c in results):
        return 1
    if args.fail_on == "warning" and any(c.errors or c.warnings for c in results):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
