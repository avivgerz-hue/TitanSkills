#!/usr/bin/env python3
"""Install TitanSkills skills into a skills folder, safely and reversibly.

    install.py plan      DEST [--action install|update|uninstall]
    install.py install   DEST [--apply]      (also updates an existing managed install)
    install.py update    DEST [--apply]
    install.py uninstall DEST [--apply]
    install.py list|verify DEST

DEST is `--scope NAME` (with --project / --home) or `--dest PATH`:

    terminal-project  <project>/.grok/skills       Grok Build Terminal UI, this repository
    terminal-user     <grok-home>/skills           Terminal UI, all projects ($GROK_HOME or ~/.grok)
    agents-project    <project>/.agents/skills     Agents Window (and Cloud Agents if committed)
    agents-user       <home>/.agents/skills        Terminal UI and Agents Window, all projects
    cursor-project    <project>/.cursor/skills     Agents Window / Cloud Agents, this repository
    cursor-user       <home>/.cursor/skills        Agents Window, this machine
    claude-project    <project>/.claude/skills     Tools that scan .claude/skills, this repository
    claude-user       <home>/.claude/skills        Tools that scan .claude/skills, all projects

For any other agent that reads Agent Skills, use `--dest PATH` with the folder its documentation names.

Nothing is written without --apply. The installer only ever creates, replaces or
removes files that its own manifest (`.groktitan-manifest.json`) lists, checked
by SHA-256. It makes no network requests, runs no commands from package
content, never touches shell startup files, PATH or host configuration, and
needs no elevated privileges. Writes are one atomic file at a time with
rollback on error; this is not a filesystem transaction.

Exit codes: 0 ok, 1 error, 2 usage, 3 unresolved conflicts or problems found.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import shlex
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import connect_lib as cl  # noqa: E402
import package  # noqa: E402

SCOPES = {
    "terminal-project": ("project", ".grok/skills"),
    "terminal-user": ("grok-home", "skills"),
    "agents-project": ("project", ".agents/skills"),
    "agents-user": ("home", ".agents/skills"),
    "cursor-project": ("project", ".cursor/skills"),
    "cursor-user": ("home", ".cursor/skills"),
    "claude-project": ("project", ".claude/skills"),
    "claude-user": ("home", ".claude/skills"),
}
MANIFEST_SCHEMA = "groktitan-install/1"
JOURNAL_SCHEMA = "groktitan-journal/1"


@dataclass
class Item:
    op: str          # create restore replace unchanged conflict remove keep missing drop
    rel: str
    detail: str = ""
    sha: str = ""    # sha of the content that should end up on disk (for create/replace/restore)


@dataclass
class Plan:
    action: str
    dest: Path
    version: str
    skills: list[str]
    items: list[Item] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    scope: str = "custom"

    def count(self, op: str) -> int:
        return sum(1 for i in self.items if i.op == op)

    @property
    def conflicts(self) -> list[Item]:
        return [i for i in self.items if i.op == "conflict"]


# --------------------------------------------------------------- destination

def resolve_dest(scope: str | None, dest: str | None, project: str | None, home: str | None,
                 grok_home: str | None) -> tuple[Path, str]:
    if bool(scope) == bool(dest):
        raise cl.ConnectError("choose exactly one of --scope or --dest")
    if dest:
        path, label = Path(dest).expanduser(), "custom"
    else:
        kind, sub = SCOPES[scope]
        if kind == "project":
            if not project:
                raise cl.ConnectError(f"--scope {scope} needs --project DIR (the repository to install into)")
            base = Path(project).expanduser()
        elif kind == "home":
            base = Path(home).expanduser() if home else Path.home()
        else:
            base = Path(grok_home).expanduser() if grok_home else (Path(os.environ["GROK_HOME"]) if os.environ.get("GROK_HOME")
                                                                  else (Path(home).expanduser() if home else Path.home()) / ".grok")
            sub = "skills"
        path, label = base / sub, scope
    path = Path(os.path.abspath(path))
    if path.parent == path or path == Path.home() or len(path.parts) < 3:
        raise cl.ConnectError(f"refusing to use {path} as an install destination")
    return path, label


def check_no_symlinks(dest: Path, rel: str) -> None:
    """Refuse to write through a symlink anywhere below dest (dest itself may be a link)."""
    cur = dest
    for part in rel.split("/"):
        cur = cur / part
        if cur.is_symlink():
            raise cl.ConnectError(f"refusing to write through a symlink: {rel}")


# ------------------------------------------------------------ manifest/journal

def load_manifest(dest: Path) -> dict | None:
    p = dest / cl.MANIFEST_NAME
    if p.is_symlink():
        raise cl.ConnectError("manifest is a symlink; refusing to read it")
    if not p.exists():
        return None
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise cl.ConnectError(f"manifest is corrupted ({exc}); fix or remove {cl.MANIFEST_NAME} by hand, "
                              "then re-run (existing files will be treated as conflicts)") from exc
    files = doc.get("files") if isinstance(doc, dict) else None
    if (not isinstance(doc, dict) or doc.get("schema") != MANIFEST_SCHEMA or not isinstance(files, dict)
            or not all(cl.is_safe_relpath(k) and isinstance(v, str) for k, v in files.items())):
        raise cl.ConnectError(f"manifest {cl.MANIFEST_NAME} is invalid or unsafe; fix or remove it by hand")
    skills = doc.get("skills", [])
    if (not isinstance(doc.get("version", "0"), str) or not isinstance(skills, list)
            or not all(isinstance(x, str) for x in skills)):
        raise cl.ConnectError(f"manifest {cl.MANIFEST_NAME} has fields of the wrong type; fix or remove it by hand")
    return doc


def load_journal(dest: Path) -> dict | None:
    p = dest / cl.JOURNAL_NAME
    if p.is_symlink():
        raise cl.ConnectError("journal is a symlink; refusing to read it")
    if not p.exists():
        return None
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
        if doc.get("schema") != JOURNAL_SCHEMA or not isinstance(doc.get("pending"), dict):
            raise ValueError("bad schema")
        return doc
    except (OSError, ValueError) as exc:
        raise cl.ConnectError(f"journal {cl.JOURNAL_NAME} is unreadable ({exc}); remove it by hand and re-run") from exc


LOCK_NAME = ".groktitan-lock"


class _Lock:
    """A lightweight guard against two TitanSkills operations on one folder. Not a distributed lock: it only notices
    another TitanSkills run that created the file first, and a crash can leave a stale file (the message says how to clear it)."""

    def __init__(self, dest: Path) -> None:
        self.path = dest / LOCK_NAME

    def __enter__(self) -> "_Lock":
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with open(self.path, "x", encoding="utf-8") as fh:
                fh.write(f"pid {os.getpid()}\n")
        except FileExistsError as exc:
            raise cl.ConnectError(f"{LOCK_NAME} exists in {self.path.parent.name}: another TitanSkills operation may be running here. "
                                  "If none is (for example after a crash), delete that file and re-run; nothing was changed") from exc
        return self

    def __exit__(self, *exc) -> None:
        self.path.unlink(missing_ok=True)


def atomic_write(path: Path, data: bytes) -> None:
    """Write via a temporary sibling that is created exclusively, so a pre-placed link is never followed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".groktitan-tmp")
    if tmp.is_symlink() or tmp.is_file():
        tmp.unlink()                      # a stale temporary of ours (or a planted link): remove the link, never follow it
    with open(tmp, "xb") as fh:
        fh.write(data)
    os.replace(tmp, path)


# -------------------------------------------------------------------- source

def load_source(from_dir: str | None, wanted: list[str] | None, with_uses: bool) -> tuple[dict[str, bytes], str, list[str], list[str]]:
    """Return ({'<skill>/<rel>': bytes}, version, skill names, notes)."""
    if from_dir:
        root = Path(from_dir)
        errs, _ = package.validate_package(root)
        if errs:
            raise cl.ConnectError("the package to install is invalid: " + "; ".join(errs[:3]))
        inv = json.loads((root / cl.INVENTORY_NAME).read_text(encoding="utf-8"))
        if inv["distribution"] not in ("skills", "agent-plugin", "native-plugin"):
            raise cl.ConnectError(f"a {inv['distribution']} package cannot be installed into a skills folder")
        skills = _read_skills(root / "skills")
        names = sorted(skills)
        if wanted:
            missing = [w for w in wanted if w not in skills]
            if missing:
                raise cl.ConnectError(f"not in the package: {', '.join(missing)}")
            names = sorted(set(wanted))
        version = inv["version"]
        files_by_skill = {n: skills[n] for n in names}
        notes = cl.check_sibling_references(files_by_skill)[1]
    else:
        cfg = cl.load_config()
        files_by_skill, notes = package.select_skills(cl.SKILLS_DIR, wanted, with_uses, cfg)
        names = sorted(files_by_skill)
        version = cfg["version"]
    tree = {f"{n}/{rel}": data for n, files in files_by_skill.items() for rel, data in files.items()}
    return tree, version, names, list(dict.fromkeys(notes))


def _read_skills(sk: Path) -> dict[str, dict[str, bytes]]:
    out: dict[str, dict[str, bytes]] = {}
    for d in sorted(sk.iterdir()):
        if d.is_dir() and not d.is_symlink():
            out[d.name] = {p.relative_to(d).as_posix(): p.read_bytes() for p in sorted(d.rglob("*"))
                           if p.is_file() and not p.is_symlink()}
    return out


# ---------------------------------------------------------------------- plan

def _local_state(dest: Path, rel: str) -> tuple[str, str]:
    """('absent'|'file'|'other', sha)."""
    p = dest / rel
    if p.is_symlink():
        return "other", ""
    if not p.exists():
        return "absent", ""
    if not p.is_file():
        return "other", ""
    return "file", cl.sha256_file(p)


def _existing_names(dest: Path, top: set[str]) -> dict[str, str]:
    """{casefolded relative path: actual relative path} for files under the skill folders about to be written."""
    out: dict[str, str] = {}
    for t in sorted(top):
        base = dest / t
        if base.is_dir() and not base.is_symlink():
            for p in base.rglob("*"):
                if p.is_file() and not p.is_symlink():
                    rel = p.relative_to(dest).as_posix()
                    out[rel.casefold()] = rel
    return out


def plan_install(action: str, dest: Path, source: dict[str, bytes], version: str, names: list[str],
                 manifest: dict | None, journal: dict | None, on_conflict: str, scope: str) -> Plan:
    plan = Plan(action, dest, version, names, scope=scope)
    managed = dict(manifest["files"]) if manifest else {}
    pending = dict(journal["pending"]) if journal else {}
    if manifest:
        if cl.version_key(manifest.get("version", "0")) > cl.version_key(version):
            plan.notes.append(f"installed version {manifest.get('version')} is newer than {version}; this would downgrade")
    on_disk_names = _existing_names(dest, {r.split("/", 1)[0] for r in source})
    for rel in sorted(source):
        if not cl.is_safe_relpath(rel):
            raise cl.ConnectError(f"unsafe path in package: {rel!r}")
        new_sha = cl.sha256_bytes(source[rel])
        state, local = _local_state(dest, rel)
        old = managed.get(rel)
        twin = on_disk_names.get(rel.casefold())
        if state == "absent" and twin and twin != rel:
            plan.items.append(Item("conflict", rel, f"a file named {twin} exists; names differing only by case collide on macOS and Windows", new_sha))
        elif state == "absent":
            plan.items.append(Item("restore" if old else "create", rel, "managed file is missing" if old else "", new_sha))
        elif state == "other":
            plan.items.append(Item("conflict", rel, "exists and is not a regular file", new_sha))
        elif local == new_sha and (old is not None or pending.get(rel) == new_sha):
            plan.items.append(Item("unchanged", rel, "", new_sha))
        elif old is not None and local == old:
            plan.items.append(Item("replace", rel, "new version of a managed file", new_sha))
        elif old is not None:
            plan.items.append(Item("conflict", rel, "managed file was modified locally", new_sha))
        else:
            kind = "identical to the package but not managed by TitanSkills" if local == new_sha else "exists and is not managed by TitanSkills"
            plan.items.append(Item("conflict", rel, kind, new_sha))
            if rel.endswith("/SKILL.md"):
                plan.notes.append(f"a skill named {rel.split('/')[0]} is already present and not managed by TitanSkills")
    for rel in sorted(set(managed) - set(source)):
        state, local = _local_state(dest, rel)
        if state == "absent":
            plan.items.append(Item("drop", rel, "obsolete and already gone"))
        elif state == "file" and local == managed[rel]:
            plan.items.append(Item("remove", rel, "obsolete managed file"))
        else:
            plan.items.append(Item("keep", rel, "obsolete but modified; left in place"))
    if on_conflict == "skip":
        plan.notes.append("conflicting files will be left as they are")
    return plan


def plan_uninstall(dest: Path, manifest: dict, remove_modified: bool, scope: str) -> Plan:
    plan = Plan("uninstall", dest, manifest.get("version", "?"), list(manifest.get("skills", [])), scope=scope)
    for rel, sha in sorted(manifest["files"].items()):
        state, local = _local_state(dest, rel)
        if state == "absent":
            plan.items.append(Item("missing", rel, "already gone"))
        elif state == "file" and local == sha:
            plan.items.append(Item("remove", rel, "managed, unmodified"))
        elif remove_modified and state == "file":
            plan.items.append(Item("remove", rel, "modified; removal approved with --remove-modified"))
        else:
            plan.items.append(Item("keep", rel, "modified or not a regular file; left in place"))
    return plan


CONFLICT_EXPLAIN = {
    "managed file was modified locally": "TitanSkills installed this file and it has changed since",
    "exists and is not managed by TitanSkills": "not in the TitanSkills manifest, so it is yours",
    "identical to the package but not managed by TitanSkills": "not in the TitanSkills manifest; content equals the package",
    "exists and is not a regular file": "a link or folder is where a file should be",
}


def _skill_of(rel: str) -> str:
    return rel.split("/", 1)[0]


def python_cmd(platform: str | None = None) -> str:
    """The interpreter name users type: `python` on Windows (python3 is often missing there), `python3` elsewhere."""
    return "python" if (platform or sys.platform) == "win32" else "python3"


def quote_arg(value: str, platform: str | None = None) -> str:
    """Quote one argument for the user's shell: POSIX quoting, or double quotes for PowerShell and cmd on Windows."""
    if (platform or sys.platform) != "win32":
        return shlex.quote(value)
    return f'"{value}"' if any(c in value for c in " \t&()';,`") else value


def apply_command(a: argparse.Namespace, action: str) -> str:
    """The exact command that applies a previewed action (so a user can copy it on this platform)."""
    q = quote_arg
    parts = [f"{python_cmd()} tools/install.py", action]
    for flag, val in (("--scope", a.scope), ("--project", a.project), ("--dest", a.dest), ("--home", a.home),
                      ("--grok-home", a.grok_home)):
        if val:
            parts.append(f"{flag} {q(val)}")
    if getattr(a, "skills", None):
        parts.append(f"--skills {q(a.skills)}")
    if getattr(a, "with_uses", False):
        parts.append("--with-uses")
    if getattr(a, "from_dir", None):
        parts.append(f"--from {q(a.from_dir)}")
    if getattr(a, "on_conflict", "abort") != "abort":
        parts.append(f"--on-conflict {a.on_conflict}")
    if getattr(a, "remove_modified", False):
        parts.append("--remove-modified")
    parts.append("--apply")
    return " ".join(parts)


def render_plan(plan: Plan, apply: bool, on_conflict: str, next_cmd: str = "") -> str:
    lines = [f"Action:       {plan.action}", f"Platform:     {sys.platform}", f"Destination:  {plan.dest}",
             f"Scope:        {plan.scope}", f"Version:      {plan.version}", f"Skills:       {', '.join(plan.skills) or '-'}"]
    counts = {k: plan.count(k) for k in ("create", "restore", "replace", "unchanged", "remove", "keep", "missing", "drop", "conflict")}
    lines.append("Changes:      " + ", ".join(f"{v} {k}" for k, v in counts.items() if v))
    many = len(plan.items) > 20
    for i in plan.items:
        if i.op in ("conflict", "keep", "remove", "replace", "restore") or (i.op == "create" and not many):
            if i.op == "remove" and many and plan.action == "uninstall":
                continue
            lines.append(f"  {i.op:9} {i.rel}" + (f"  ({i.detail})" if i.detail else ""))
            if i.op == "conflict":
                lines.append(f"            why: {CONFLICT_EXPLAIN.get(i.detail, i.detail)}")
                lines.append("            if you continue: skip leaves it as it is; overwrite saves a "
                             f"{cl.BACKUP_SUFFIX} copy first, then replaces it")
    if many:
        for op in ("create", "remove"):
            per: dict[str, int] = {}
            for i in plan.items:
                if i.op == op and (op == "create" or plan.action == "uninstall"):
                    per[_skill_of(i.rel)] = per.get(_skill_of(i.rel), 0) + 1
            if per:
                lines.append(f"  {op} by skill: " + ", ".join(f"{k} ({v})" for k, v in sorted(per.items())))
    for n in plan.notes:
        lines.append(f"note: {n}")
    if plan.conflicts:
        lines.append(f"{len(plan.conflicts)} conflict(s): " + ("will be handled with --on-conflict " + on_conflict
                     if on_conflict != "abort" else "re-run with --on-conflict skip (leave them) or overwrite (back up, then replace)"))
    lines.append("Known limits: static install only; whether the host discovers or follows these skills is not checked here.")
    if apply:
        lines.append("Applied.")
        if plan.action != "uninstall":
            lines.append(f"Next: {python_cmd()} tools/doctor.py check --dest {quote_arg(str(plan.dest))}"
                         "  (a file check only; it cannot tell whether Grok lists the skills).")
    else:
        lines.append("Preview only: nothing was written.")
        if next_cmd:
            lines.append(f"To apply exactly this: {next_cmd}")
    return "\n".join(lines)


def plan_to_json(plan: Plan, applied: bool, extra: dict | None = None) -> dict:
    doc = {"action": plan.action, "destination": str(plan.dest), "scope": plan.scope, "version": plan.version,
           "skills": plan.skills, "applied": applied, "notes": plan.notes,
           "counts": {k: plan.count(k) for k in ("create", "restore", "replace", "unchanged", "remove", "keep", "missing", "drop", "conflict")},
           "items": [{"op": i.op, "path": i.rel, "detail": i.detail} for i in plan.items]}
    doc.update(extra or {})
    return doc


# --------------------------------------------------------------------- apply

class Undo:
    def __init__(self) -> None:
        self.steps: list[tuple[str, Path, bytes | None]] = []

    def run(self) -> None:
        for kind, path, data in reversed(self.steps):
            try:
                if kind == "delete" and path.exists():
                    path.unlink()
                elif kind == "write" and data is not None:
                    atomic_write(path, data)
            except OSError:
                pass


def apply_install(plan: Plan, source: dict[str, bytes], manifest: dict | None, on_conflict: str) -> dict:
    dest = plan.dest
    if plan.conflicts and on_conflict == "abort":
        raise cl.ConnectError("unresolved conflicts; nothing was changed")
    work = [i for i in plan.items if i.op in ("create", "restore", "replace", "remove")
            or (i.op == "conflict" and on_conflict == "overwrite")]
    for i in plan.items:
        check_no_symlinks(dest, i.rel)
    try:
        dest.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise cl.ConnectError(f"cannot create {dest}: {exc}") from exc
    pending = {i.rel: i.sha for i in work if i.op != "remove"}
    atomic_write(dest / cl.JOURNAL_NAME, _json({"schema": JOURNAL_SCHEMA, "action": plan.action, "version": plan.version,
                                                   "pending": pending}))
    undo = Undo()
    undo.steps.append(("delete", dest / cl.JOURNAL_NAME, None))
    new_files: dict[str, str] = {}
    try:
        for i in plan.items:
            target = dest / i.rel
            if i.op in ("create", "restore"):
                undo.steps.append(("delete", target, None))
                atomic_write(target, source[i.rel])
            elif i.op == "replace" or (i.op == "conflict" and on_conflict == "overwrite" and target.is_file()):
                old = target.read_bytes()
                if i.op == "replace" and cl.sha256_bytes(old) != (manifest or {}).get("files", {}).get(i.rel):
                    raise cl.ConnectError(f"{i.rel} changed since the plan was made; nothing further was replaced")
                if i.op == "conflict":
                    bak = target.with_name(target.name + cl.BACKUP_SUFFIX)
                    if bak.exists():
                        raise cl.ConnectError(f"backup already exists, not overwriting it: {bak.name}")
                    atomic_write(bak, old)
                    undo.steps.append(("delete", bak, None))
                undo.steps.append(("write", target, old))
                atomic_write(target, source[i.rel])
            elif i.op == "conflict" and on_conflict == "overwrite":
                raise cl.ConnectError(f"cannot replace {i.rel}: " + ("a file whose name differs only by letter case exists; "
                                      "rename or remove that file yourself" if not target.exists() else "not a regular file"))
            elif i.op == "remove":
                old = target.read_bytes()
                if cl.sha256_bytes(old) != (manifest or {}).get("files", {}).get(i.rel):
                    raise cl.ConnectError(f"{i.rel} changed since the plan was made; nothing further was removed")
                undo.steps.append(("write", target, old))
                target.unlink()
                _prune_empty(dest, target.parent)
            if i.op in ("create", "restore", "replace", "unchanged") or (i.op == "conflict" and on_conflict == "overwrite"):
                new_files[i.rel] = i.sha
            elif i.op == "conflict" and manifest and i.rel in manifest["files"]:
                new_files[i.rel] = manifest["files"][i.rel]      # skipped managed file stays tracked as-is
            elif i.op == "keep" and manifest and i.rel in manifest["files"]:
                new_files[i.rel] = manifest["files"][i.rel]
        doc = {"schema": MANIFEST_SCHEMA, "version": plan.version, "distribution": "skills", "scope": plan.scope,
               "skills": plan.skills, "optional_components": [], "files": dict(sorted(new_files.items())),
               "installed": datetime.date.today().isoformat()}
        atomic_write(dest / cl.MANIFEST_NAME, _json(doc))
        (dest / cl.JOURNAL_NAME).unlink(missing_ok=True)
        return doc
    except (OSError, cl.ConnectError) as exc:
        undo.run()
        raise cl.ConnectError(f"{exc}; changes made so far were rolled back") from exc


def apply_uninstall(plan: Plan, manifest: dict) -> list[str]:
    dest = plan.dest
    for i in plan.items:
        check_no_symlinks(dest, i.rel)
    left: dict[str, str] = {}
    for n, i in enumerate(plan.items):
        target = dest / i.rel
        if i.op == "remove":
            try:
                if not plan_force_ok(i, target, manifest):
                    left[i.rel] = manifest["files"][i.rel]       # changed since the plan: keep it, report it
                    continue
                target.unlink()
            except OSError as exc:
                # Interrupted: keep every file not yet removed in the manifest so the state stays truthful and re-runnable.
                for j in plan.items[n:]:
                    if j.op in ("remove", "keep"):
                        left[j.rel] = manifest["files"][j.rel]
                atomic_write(dest / cl.MANIFEST_NAME, _json(dict(manifest, files=dict(sorted(left.items())))))
                raise cl.ConnectError(f"uninstall stopped at {i.rel}: {exc}; the manifest lists what remains, re-run to continue") from exc
            _prune_empty(dest, target.parent)
        elif i.op == "keep":
            left[i.rel] = manifest["files"][i.rel]
    if left:
        doc = dict(manifest, files=dict(sorted(left.items())))
        atomic_write(dest / cl.MANIFEST_NAME, _json(doc))
    else:
        (dest / cl.MANIFEST_NAME).unlink(missing_ok=True)
        (dest / cl.JOURNAL_NAME).unlink(missing_ok=True)
    return sorted(left)


def plan_force_ok(item: Item, target: Path, manifest: dict) -> bool:
    """At apply time a file is removed only if it still matches the manifest, or its removal was explicitly approved."""
    if "--remove-modified" in item.detail:
        return True
    return target.is_file() and not target.is_symlink() and cl.sha256_file(target) == manifest["files"][item.rel]


def _prune_empty(dest: Path, d: Path) -> None:
    """Remove directories left empty by our own removals, never dest itself."""
    while d != dest and dest in d.parents:
        try:
            d.rmdir()
        except OSError:
            return
        d = d.parent


def _json(doc: object) -> bytes:
    return (json.dumps(doc, indent=2, sort_keys=True) + "\n").encode("utf-8")


# ----------------------------------------------------------------------- CLI

def verify_install(dest: Path) -> tuple[dict | None, list[str]]:
    manifest = load_manifest(dest)
    if manifest is None:
        return None, ["no TitanSkills manifest here; nothing is managed by TitanSkills"]
    problems: list[str] = []
    for rel, sha in sorted(manifest["files"].items()):
        state, local = _local_state(dest, rel)
        if state == "absent":
            problems.append(f"missing: {rel}")
        elif state != "file" or local != sha:
            problems.append(f"modified: {rel}")
    if (dest / cl.JOURNAL_NAME).exists():
        problems.append("interrupted installation: re-run install or update with --apply to finish")
    return manifest, problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "install", "update", "uninstall", "list", "verify"):
        p = sub.add_parser(name)
        p.add_argument("--scope", choices=sorted(SCOPES))
        p.add_argument("--dest")
        p.add_argument("--project")
        p.add_argument("--home")
        p.add_argument("--grok-home")
        p.add_argument("--json", action="store_true")
        if name in ("plan", "install", "update", "uninstall"):
            p.add_argument("--apply", action="store_true")
            p.add_argument("--on-conflict", choices=("abort", "skip", "overwrite"), default="abort")
        if name in ("plan", "install", "update"):
            p.add_argument("--skills", help="comma-separated skill names (default: all)")
            p.add_argument("--with-uses", action="store_true")
            p.add_argument("--from", dest="from_dir", help="a built package folder instead of the source tree")
            p.add_argument("--allow-downgrade", action="store_true")
        if name in ("plan", "uninstall"):
            p.add_argument("--remove-modified", action="store_true")
        if name == "plan":
            p.add_argument("--action", choices=("install", "update", "uninstall"), default="install")
    a = ap.parse_args(argv)
    try:
        dest, scope = resolve_dest(a.scope, a.dest, a.project, a.home, a.grok_home)
        if a.cmd in ("list", "verify"):
            manifest, problems = verify_install(dest)
            if a.json:
                print(json.dumps({"destination": str(dest), "installed": manifest is not None, "problems": problems,
                                  "version": manifest and manifest.get("version"), "skills": manifest and manifest.get("skills")}, indent=2))
            elif manifest:
                print(f"{dest}: TitanSkills {manifest['version']}, skills: {', '.join(manifest['skills'])}, {len(manifest['files'])} managed files")
                for p in problems:
                    print(f"  problem: {p}")
                if a.cmd == "verify" and not problems:
                    print("  all managed files match the manifest (file integrity only; this is not a security guarantee)")
            else:
                print(f"{dest}: {problems[0]}")
            return 3 if (a.cmd == "verify" and (problems or not manifest)) else 0
        action = a.action if a.cmd == "plan" else a.cmd
        apply = getattr(a, "apply", False) and a.cmd != "plan"
        manifest = load_manifest(dest)
        if action == "uninstall":
            if manifest is None:
                raise cl.ConnectError("nothing to uninstall: no TitanSkills manifest in this folder")
            plan = plan_uninstall(dest, manifest, a.remove_modified if hasattr(a, "remove_modified") else False, scope)
            if not a.json:
                print(render_plan(plan, apply, a.on_conflict, apply_command(a, "uninstall")))
            left: list[str] = []
            if apply:
                with _Lock(dest):
                    left = apply_uninstall(plan, manifest)
                if not a.json:
                    print("Remaining files: " + (", ".join(left) if left else "none"))
                    print("Files you changed were kept on purpose; delete them yourself if you no longer want them."
                          if left else "Everything TitanSkills installed here has been removed.")
            if a.json:
                print(json.dumps(plan_to_json(plan, apply, {"remaining": left}), indent=2))
            return 0
        wanted = [s for s in (a.skills or "").split(",") if s] or None
        source, version, names, notes = load_source(a.from_dir, wanted, a.with_uses)
        journal = load_journal(dest)
        if action == "update" and manifest is None:
            raise cl.ConnectError("no TitanSkills install here to update; use install")
        if manifest and not a.allow_downgrade and cl.version_key(manifest.get("version", "0")) > cl.version_key(version):
            raise cl.ConnectError(f"installed version {manifest['version']} is newer than {version}; use --allow-downgrade")
        plan = plan_install(action, dest, source, version, names, manifest, journal, a.on_conflict, scope)
        plan.notes += notes
        blocked = apply and bool(plan.conflicts) and a.on_conflict == "abort"
        if not a.json:
            print(render_plan(plan, apply and not blocked, a.on_conflict, apply_command(a, "update" if action == "update" else "install")))
        if blocked:
            if a.json:
                print(json.dumps(plan_to_json(plan, False, {"blocked": "unresolved conflicts"}), indent=2))
            print("error: unresolved conflicts; nothing was changed", file=sys.stderr)
            return 3
        if apply:
            with _Lock(dest):
                apply_install(plan, source, manifest, a.on_conflict)
        if a.json:
            print(json.dumps(plan_to_json(plan, apply), indent=2))
        return 0
    except cl.ConnectError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
