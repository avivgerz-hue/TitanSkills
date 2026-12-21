#!/usr/bin/env python3
"""Shared helpers for Titan Connect (packaging, installing, diagnosing).

Standard library only. Nothing here touches the network, runs a subprocess or
reads outside the paths it is given. All functions treat file names and file
contents as untrusted data.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
CONFIG_PATH = ROOT / "distribution" / "connect.json"

MANIFEST_NAME = ".groktitan-manifest.json"
JOURNAL_NAME = ".groktitan-journal.json"
INVENTORY_NAME = "groktitan-package.json"
BACKUP_SUFFIX = ".groktitan-bak"

SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SIBLING_RE = re.compile(r"\.\./([a-z][a-z0-9-]*)/([A-Za-z0-9_][A-Za-z0-9_./-]*)")
TEXT_SUFFIXES = {".md", ".txt", ".py", ".sh", ".js", ".mjs", ".ts", ".json", ".yaml", ".yml", ".toml"}
ABSOLUTE_PATH_RE = re.compile(r"(?<![\w.])(/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+|[A-Z]:\\Users\\)")


class ConnectError(Exception):
    """A problem the user can act on; message is safe to print."""


def load_config(path: Path | None = None) -> dict:
    try:
        cfg = json.loads((path or CONFIG_PATH).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ConnectError(f"cannot read distribution config: {exc}") from exc
    if cfg.get("schema") != "groktitan-connect/1":
        raise ConnectError("distribution config has an unknown schema")
    return cfg


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def is_safe_relpath(rel: str) -> bool:
    """True for a plain relative POSIX path with no traversal, drive or NUL."""
    if not rel or "\x00" in rel or "\\" in rel or rel.startswith("/") or re.match(r"^[A-Za-z]:", rel):
        return False
    parts = rel.split("/")
    return all(p not in ("", ".", "..") for p in parts)


def excluded(rel: str, cfg: dict) -> bool:
    parts = rel.split("/")
    if any(p in cfg["exclude_dirs"] for p in parts[:-1]):
        return True
    name = parts[-1]
    if name in cfg["exclude_names"] or name.startswith(".env"):
        return True
    return any(name.endswith(s) for s in cfg["exclude_suffixes"])


def collect_skill_files(skill_dir: Path, cfg: dict) -> dict[str, bytes]:
    """Return {relpath: bytes} for the files of one skill that belong in a package.

    Symlinks are refused (not followed), so a package never pulls in a file from
    outside the skill folder.
    """
    files: dict[str, bytes] = {}
    for dirpath, dirnames, filenames in os.walk(skill_dir, followlinks=False):
        base = Path(dirpath)
        for d in sorted(dirnames):
            if (base / d).is_symlink():
                raise ConnectError(f"symlink not allowed in a skill: {(base / d).relative_to(skill_dir.parent)}")
        dirnames[:] = sorted(d for d in dirnames if d not in cfg["exclude_dirs"])
        for name in sorted(filenames):
            full = base / name
            rel = full.relative_to(skill_dir).as_posix()
            if full.is_symlink():
                raise ConnectError(f"symlink not allowed in a skill: {skill_dir.name}/{rel}")
            if excluded(rel, cfg):
                continue
            if not is_safe_relpath(rel):
                raise ConnectError(f"unsafe file name in {skill_dir.name}: {rel!r}")
            size = full.stat().st_size
            if size > cfg["max_file_bytes"]:
                raise ConnectError(f"{skill_dir.name}/{rel} is {size} bytes (limit {cfg['max_file_bytes']})")
            files[rel] = full.read_bytes()
    return files


def discover_skill_names(skills_root: Path) -> list[str]:
    if not skills_root.is_dir():
        raise ConnectError(f"skills folder not found: {skills_root}")
    return sorted(p.name for p in skills_root.iterdir()
                  if p.is_dir() and not p.is_symlink() and (p / "SKILL.md").is_file())


def read_skill_name(skill_md: str) -> str | None:
    if not skill_md.startswith("---"):
        return None
    head = skill_md.split("---", 2)
    if len(head) < 3:
        return None
    m = re.search(r"^name:\s*(\S+)\s*$", head[1], re.M)
    return m.group(1).strip("\"'") if m else None


def sibling_uses(files_by_skill: dict[str, dict[str, bytes]]) -> dict[str, dict[str, list[str]]]:
    """Find `../<sibling>/<path>` mentions: {skill: {sibling: [paths]}}.

    The convention in TitanSkills text is that these paths are relative to the
    skill folder, so `../titan-verify/scripts/x.py` names a sibling skill.
    """
    uses: dict[str, dict[str, list[str]]] = {}
    for skill, files in files_by_skill.items():
        for rel, data in files.items():
            if Path(rel).suffix not in TEXT_SUFFIXES:
                continue
            text = data.decode("utf-8", "replace")
            for m in SIBLING_RE.finditer(text):
                sib, path = m.group(1), m.group(2).rstrip(".,;:)`'\"")
                if sib != skill:
                    uses.setdefault(skill, {}).setdefault(sib, [])
                    if path not in uses[skill][sib]:
                        uses[skill][sib].append(path)
    return uses


def check_sibling_references(files_by_skill: dict[str, dict[str, bytes]]) -> tuple[list[str], list[str]]:
    """Return (errors, notes). A mention of an installed sibling must resolve;
    a mention of a sibling that is not installed is a note (the text calls it
    optional), listed so nobody is surprised."""
    errors: list[str] = []
    notes: list[str] = []
    for skill, sibs in sorted(sibling_uses(files_by_skill).items()):
        for sib, paths in sorted(sibs.items()):
            if sib not in files_by_skill:
                notes.append(f"{skill} mentions {sib}, which is not included (optional helper unavailable)")
                continue
            for p in paths:
                if p not in files_by_skill[sib]:
                    errors.append(f"{skill} refers to ../{sib}/{p}, which does not exist")
    return errors, notes


def check_markdown_links(files_by_skill: dict[str, dict[str, bytes]]) -> list[str]:
    """Relative Markdown links must land on a file inside the same skill."""
    errors: list[str] = []
    link = re.compile(r"\[[^\]]*\]\(([^)\s#]+)(?:#[^)]*)?\)")
    for skill, files in sorted(files_by_skill.items()):
        for rel, data in sorted(files.items()):
            if not rel.endswith(".md"):
                continue
            for m in link.finditer(data.decode("utf-8", "replace")):
                target = m.group(1)
                if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith("/"):
                    continue
                joined = os.path.normpath(os.path.join(os.path.dirname(rel), target)).replace(os.sep, "/")
                if joined.startswith(".."):
                    errors.append(f"{skill}/{rel}: link leaves the skill folder: {target}")
                elif joined not in files:
                    errors.append(f"{skill}/{rel}: broken link: {target}")
    return errors


def find_absolute_paths(files_by_skill: dict[str, dict[str, bytes]]) -> list[str]:
    hits: list[str] = []
    for skill, files in sorted(files_by_skill.items()):
        for rel, data in sorted(files.items()):
            if Path(rel).suffix in TEXT_SUFFIXES and ABSOLUTE_PATH_RE.search(data.decode("utf-8", "replace")):
                hits.append(f"{skill}/{rel}")
    return hits


def case_collisions(paths: list[str]) -> list[str]:
    seen: dict[str, str] = {}
    out: list[str] = []
    for p in sorted(paths):
        k = p.lower()
        if k in seen and seen[k] != p:
            out.append(f"{seen[k]} and {p} differ only by case")
        seen.setdefault(k, p)
    return out


def version_tuple(version: str) -> tuple[int, ...]:
    core = version.split("-", 1)[0].split("+", 1)[0]
    try:
        return tuple(int(x) for x in core.split("."))
    except ValueError:
        return (0,)


SEMVER_RE = re.compile(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?")


def is_semver(version: object) -> bool:
    """True for a Semantic Versioning 2.0.0 string such as 0.12.0-preview.1."""
    return isinstance(version, str) and SEMVER_RE.fullmatch(version) is not None


def version_key(version: str) -> tuple:
    """Sortable key following semver precedence: a pre-release sorts before its release.

    Unparseable input sorts lowest, so a damaged manifest never looks newer than a real package.
    """
    m = SEMVER_RE.fullmatch(version) if isinstance(version, str) else None
    if not m:
        return ((0, 0, 0), 0, ())
    core = tuple(int(m.group(i)) for i in (1, 2, 3))
    if m.group(4) is None:
        return (core, 1, ())
    ids = tuple((0, int(x), "") if x.isdigit() else (1, 0, x) for x in m.group(4).split("."))
    return (core, 0, ids)


def validate_agent_plugin_manifest(doc: object) -> list[str]:
    """Check plugin.json against the Agent Plugins 1.0.0 manifest rules.

    Source: https://agent-plugins.org/plugin-authors/manifest (inspected
    2026-12-16): the schema is closed; `$schema` and `name` are required; the
    name is 1-64 characters of lowercase letters, digits, hyphens and periods,
    starting and ending alphanumeric, with no `--` or `..`.
    """
    errs: list[str] = []
    if not isinstance(doc, dict):
        return ["plugin.json must be a JSON object"]
    allowed = {"$schema", "name", "version", "description", "author", "homepage", "repository",
               "license", "keywords", "extensions"}
    for k in sorted(set(doc) - allowed):
        errs.append(f"unknown top-level field: {k}")
    if doc.get("$schema") != "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json":
        errs.append("$schema must be https://agent-plugins.org/schemas/1.0.0/plugin.schema.json")
    errs += _check_plugin_name(doc.get("name"))
    for k in ("version", "description", "homepage", "repository", "license"):
        if k in doc and not isinstance(doc[k], str):
            errs.append(f"{k} must be a string")
    if "keywords" in doc and not (isinstance(doc["keywords"], list) and all(isinstance(x, str) for x in doc["keywords"])):
        errs.append("keywords must be an array of strings")
    if "author" in doc:
        a = doc["author"]
        if not isinstance(a, dict) or set(a) - {"name", "email", "url"} or not all(isinstance(v, str) for v in a.values()):
            errs.append("author must be an object with only string name, email, url")
    return errs


def validate_native_plugin_manifest(doc: object) -> list[str]:
    """Check .cursor-plugin/plugin.json against the documented Grok Build plugin fields.

    Source: https://docs.grok.com/build/agents-window/reference/plugins
    (inspected 2026-12-16). Only `name` is required.
    """
    errs: list[str] = []
    if not isinstance(doc, dict):
        return [".cursor-plugin/plugin.json must be a JSON object"]
    allowed = {"name", "description", "version", "author", "homepage", "repository", "license", "keywords",
               "logo", "rules", "agents", "skills", "commands", "hooks", "mcpServers", "variables"}
    for k in sorted(set(doc) - allowed):
        errs.append(f"unknown field: {k}")
    errs += _check_plugin_name(doc.get("name"))
    for k in ("description", "version", "homepage", "repository", "license", "logo"):
        if k in doc and not isinstance(doc[k], str):
            errs.append(f"{k} must be a string")
    if "author" in doc and not (isinstance(doc["author"], dict) and isinstance(doc["author"].get("name"), str)):
        errs.append("author must be an object with a string name")
    for k in ("rules", "agents", "skills", "commands"):
        for v in ([doc[k]] if isinstance(doc.get(k), str) else doc.get(k, []) if isinstance(doc.get(k), list) else []):
            if not isinstance(v, str) or not is_safe_relpath(v.removeprefix("./").rstrip("/")):
                errs.append(f"{k} path must be relative with no '..': {v!r}")
    return errs


def validate_marketplace_manifest(doc: object, plugin_exists) -> list[str]:
    """Check .cursor-plugin/marketplace.json against the documented fields.

    Source: https://docs.grok.com/build/agents-window/reference/plugins,
    "Marketplace manifest format". `plugin_exists(source)` says whether
    `<source>/.cursor-plugin/plugin.json` exists in the package.
    """
    errs: list[str] = []
    if not isinstance(doc, dict):
        return ["marketplace.json must be a JSON object"]
    if not isinstance(doc.get("name"), str) or not SKILL_NAME_RE.match(str(doc.get("name"))):
        errs.append("marketplace name must be kebab-case")
    owner = doc.get("owner")
    if not (isinstance(owner, dict) and isinstance(owner.get("name"), str)):
        errs.append("owner must be an object with a string name")
    plugins = doc.get("plugins")
    if not isinstance(plugins, list) or not plugins:
        errs.append("plugins must be a non-empty array")
        return errs
    names: set[str] = set()
    for i, p in enumerate(plugins):
        if not isinstance(p, dict):
            errs.append(f"plugins[{i}] must be an object")
            continue
        n = p.get("name")
        if not isinstance(n, str) or not _check_plugin_name(n) == []:
            errs.append(f"plugins[{i}] has an invalid name")
        elif n in names:
            errs.append(f"duplicate plugin name: {n}")
        else:
            names.add(n)
        src = p.get("source")
        if not isinstance(src, str) or not is_safe_relpath(src.removeprefix("./")):
            errs.append(f"plugins[{i}].source must be a relative path with no '..'")
        elif not plugin_exists(src.removeprefix("./")):
            errs.append(f"plugins[{i}].source has no .cursor-plugin/plugin.json: {src}")
    return errs


def _check_plugin_name(name: object) -> list[str]:
    if not isinstance(name, str) or not name:
        return ["name is required and must be a string"]
    if len(name) > 64:
        return ["name is longer than 64 characters"]
    if not re.match(r"^[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?$", name) or "--" in name or ".." in name:
        return ["name must use lowercase letters, digits, hyphens and periods, start and end alphanumeric, with no '--' or '..'"]
    return []


_WIN_RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}


def portable_path_problems(paths: list[str]) -> list[str]:
    """Names that work on Linux but cannot be created on Windows (reserved or restricted names).

    A static check on names only (case collisions: see case_collisions). It does not test any other operating system.
    """
    out: set[str] = set()
    for p in paths:
        for part in p.split("/"):
            stem = part.split(".", 1)[0].casefold()
            if stem in _WIN_RESERVED:
                out.add(f"reserved device name on Windows: {p!r}")
            elif part != part.rstrip(" .") or any(c in part for c in '<>:"|?*\\'):
                out.add(f"name not allowed on Windows: {p!r}")
    return sorted(out)
