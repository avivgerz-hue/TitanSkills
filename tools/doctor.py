#!/usr/bin/env python3
"""Titan Doctor: inspect a TitanSkills installation or package, and say what is known.

    doctor.py check --scope agents-project --project DIR
    doctor.py check --dest SKILLS_DIR [--also OTHER_SKILLS_DIR ...]
    doctor.py check --bundle BUILT_PACKAGE_DIR
    doctor.py check ... [--evidence FILE] [--json]

It reads only the folders you name (and the documented skills folder of the
scope you choose). It never searches your home folder, never prints
environment variables, never runs a command from package content and makes no
network requests. Exit codes: 0 no errors, 3 errors found, 1 usage/IO error.

Evidence levels it reports (they are separate on purpose):
  STATICALLY_VALID        files and structure satisfy TitanSkills's rules (checked here)
  DOCUMENTATION_SUPPORTED the layout matches official documentation (from distribution/compat.json)
  HOST_DISCOVERED         a host reported discovering the skills (only via --evidence)
  LIVE_VERIFIED           an authorized runtime test showed the behaviour (only via --evidence)
File existence never implies the last two.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import connect_lib as cl  # noqa: E402
import install  # noqa: E402
import package  # noqa: E402
import validate_skills  # noqa: E402

COMPAT_PATH = cl.ROOT / "distribution" / "compat.json"
EVIDENCE_LEVELS = ("host_discovered", "live_verified")
LEVEL_NAMES = {"static": "STATICALLY_VALID", "documented": "DOCUMENTATION_SUPPORTED",
               "host_discovered": "HOST_DISCOVERED", "live_verified": "LIVE_VERIFIED"}


# code -> (what it means for you, whether it stops the install from working). Ordinary language, no guesses about the host.
IMPACT = {
    "dest-missing": ("There is nothing to check: no skills folder exists here.", True),
    "no-skills": ("A host will find no skills in this folder.", True),
    "name-mismatch": ("A host may refuse the skill because its name and folder differ.", True),
    "skill-invalid": ("The skill may be skipped or misread by a host.", True),
    "duplicate-skill": ("A host may list the skill twice or choose either copy. Nothing is deleted.", False),
    "broken-reference": ("Routing between TitanSkills skills fails for that link; each skill still loads on its own.", False),
    "broken-link": ("A documentation link inside a skill points nowhere; the skill still loads.", False),
    "absolute-path": ("The skill mentions a path that only exists on one machine.", False),
    "optional-helper-absent": ("Only the deterministic helper scripts of the missing skill are unavailable.", False),
    "interrupted-install": ("Some files may be missing and the manifest may not list every file.", True),
    "lock-present": ("A new install, update or uninstall will refuse to start until the lock is cleared.", True),
    "manifest-corrupt": ("update, uninstall and verify cannot work until the manifest is repaired.", True),
    "unmanaged": ("The installer cannot update or uninstall these files because it does not own them.", False),
    "managed-modified": ("Your edit is kept. update will report a conflict and will not overwrite it.", False),
    "managed-missing": ("A skill file is absent, so that skill may not work fully.", True),
    "managed-interrupted": ("The previous install did not finish.", True),
    "unmanaged-skill": ("TitanSkills will not touch that folder.", False),
    "package-invalid": ("This package should not be installed.", True),
    "python-old": ("Helper scripts are untested on this Python version.", False),
    "python-not-on-path": ("An agent shell cannot run the helper scripts; the skills still load.", False),
    "evidence-unreadable": ("The evidence file is ignored, so no extra level is reported.", False),
    "evidence-invalid": ("The evidence file is ignored, so no extra level is reported.", False),
}


class Finding:
    def __init__(self, level: str, code: str, message: str, hint: str = "") -> None:
        self.level, self.code, self.message, self.hint = level, code, message, hint

    @property
    def impact(self) -> str:
        return IMPACT.get(self.code, ("", False))[0]

    @property
    def blocks(self) -> bool:
        return IMPACT.get(self.code, ("", self.level == "error"))[1]

    def as_dict(self) -> dict:
        return {"level": self.level, "code": self.code, "message": self.message, "hint": self.hint,
                "impact": self.impact, "blocks_operation": self.blocks}


def _skills_in(dest: Path) -> dict[str, dict[str, bytes]]:
    out: dict[str, dict[str, bytes]] = {}
    if not dest.is_dir():
        return out
    for d in sorted(dest.iterdir()):
        if d.is_dir() and not d.is_symlink() and (d / "SKILL.md").is_file():
            out[d.name] = {p.relative_to(d).as_posix(): p.read_bytes() for p in sorted(d.rglob("*"))
                           if p.is_file() and not p.is_symlink()}
    return out


def check_skills_dir(dest: Path, also: list[Path], managed: bool) -> list[Finding]:
    f: list[Finding] = []
    if not dest.is_dir():
        return [Finding("error", "dest-missing", f"{dest} does not exist or is not a folder",
                        "Install first (tools/install.py install ... --apply), or check the path.")]
    skills = _skills_in(dest)
    if not skills:
        f.append(Finding("error", "no-skills", f"no skill folders (with SKILL.md) directly inside {dest}",
                         "Skills must be immediate children, for example <dest>/titan-core/SKILL.md."))
    names: dict[str, list[str]] = {}
    for name, files in skills.items():
        n = cl.read_skill_name(files["SKILL.md"].decode("utf-8", "replace"))
        names.setdefault(n or f"?{name}", []).append(str(dest / name))
        if n != name:
            f.append(Finding("error", "name-mismatch", f"{name}: frontmatter name is {n!r}", "Folder name and name must match."))
        rep = validate_skills.validate_skill(dest / name, strict_spec=True)
        for e in rep.errors:
            f.append(Finding("error", "skill-invalid", f"{name}: {e}"))
    for other in also:
        for name, files in _skills_in(other).items():
            n = cl.read_skill_name(files["SKILL.md"].decode("utf-8", "replace")) or name
            names.setdefault(n, []).append(str(other / name))
    for n, locs in sorted(names.items()):
        if len(locs) > 1:
            f.append(Finding("warn", "duplicate-skill", f"skill {n!r} found in {len(locs)} places: {', '.join(locs)}",
                             "A host may list it twice or prefer one copy. Keep one install per skill."))
    errs, notes = cl.check_sibling_references(skills)
    f += [Finding("error", "broken-reference", e, "Reinstall the missing file or the whole set.") for e in errs]
    f += [Finding("info", "optional-helper-absent", n) for n in notes]
    f += [Finding("error", "broken-link", e) for e in cl.check_markdown_links(skills)]
    f += [Finding("warn", "absolute-path", f"machine-specific path in {h}") for h in cl.find_absolute_paths(skills)]
    if (dest / install.LOCK_NAME).exists():
        f.append(Finding("warn", "lock-present", f"{install.LOCK_NAME} exists in the skills folder",
                         "If no install, update or uninstall is running (for example after a crash), delete that one file and re-run."))
    if (dest / cl.JOURNAL_NAME).exists():
        f.append(Finding("warn", "interrupted-install", "an earlier install or update did not finish (journal present)",
                         "Re-run install.py install --apply (or update --apply) to finish it."))
    if managed:
        try:
            manifest, problems = install.verify_install(dest)
        except cl.ConnectError as exc:
            return f + [Finding("error", "manifest-corrupt", str(exc))]
        if manifest is None:
            f.append(Finding("info", "unmanaged", "no TitanSkills manifest: these files were not installed by tools/install.py",
                             "Uninstall and update through the installer only work on managed installs."))
        else:
            f.append(Finding("info", "installed", f"TitanSkills {manifest.get('version', '?')}: {len(manifest['skills'])} skill(s), "
                             f"{len(manifest['files'])} managed files; packaged version here is {cl.load_config()['version']}"))
            for p in problems:
                kind = p.split(":")[0]
                f.append(Finding("warn" if kind == "modified" else "error", f"managed-{kind.split()[0]}", p,
                                 ("Run install.py update --apply to restore the missing file." if kind == "missing"
                                  else "Keep your edit, or run install.py update --on-conflict overwrite --apply "
                                       "(saves a .groktitan-bak copy first).") if kind in ("missing", "modified")
                                 else "Re-run install.py install --apply to finish."))
            extra = sorted(set(skills) - set(manifest["skills"]))
            f += [Finding("info", "unmanaged-skill", f"{n} is in this folder but not managed by TitanSkills") for n in extra]
    return f


def check_bundle(root: Path) -> list[Finding]:
    errs, warns = package.validate_package(root)
    f = [Finding("error", "package-invalid", e) for e in errs]
    f += [Finding("info", "package-note", w) for w in warns]
    return f


def check_environment() -> list[Finding]:
    f = [Finding("info", "python", f"Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro} "
                 "(helper scripts need Python 3; the test suite is run on 3.11-3.13)")]
    if sys.version_info < (3, 10):
        f.append(Finding("warn", "python-old", "Python is older than 3.10; helper scripts are untested there"))
    if shutil.which("python3") is None and shutil.which("python") is None:
        f.append(Finding("warn", "python-not-on-path", "no python3 on PATH: helper scripts cannot run from an agent shell"))
    f.append(Finding("info", "node", "node found (optional layout probe also needs Playwright, not checked here)"
                     if shutil.which("node") else "node not found: the optional layout probe is unavailable; everything else works"))
    return f


def read_evidence(path: Path) -> tuple[dict | None, list[Finding]]:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return None, [Finding("error", "evidence-unreadable", f"{path}: {exc}")]
    need = ("schema", "level", "surface", "host_version", "date", "method", "summary")
    miss = [k for k in need if k not in doc] if isinstance(doc, dict) else list(need)
    if miss or doc.get("schema") != "groktitan-evidence/1" or doc.get("level") not in EVIDENCE_LEVELS:
        return None, [Finding("error", "evidence-invalid", f"evidence needs {', '.join(need)}; level must be one of {EVIDENCE_LEVELS}")]
    return doc, []


def load_compat() -> dict:
    return json.loads(COMPAT_PATH.read_text(encoding="utf-8"))


def levels_reached(findings: list[Finding], scope: str | None, evidence: dict | None) -> dict[str, str]:
    compat = load_compat()
    out = {"static": "reached" if not any(x.level == "error" for x in findings) else "not reached (errors above)"}
    doc = compat["scopes"].get(scope or "")
    out["documented"] = (f"reached: {doc['surfaces']} ({doc['source']}, inspected {compat['inspected']})" if doc
                         else "not assessed for a custom folder")
    out["host_discovered"] = "not established"
    out["live_verified"] = "not established"
    if evidence:
        out[evidence["level"]] = f"claimed by an evidence file ({evidence['surface']}, host {evidence['host_version']}, " \
                                 f"{evidence['date']}); not independently checked"
        if evidence["level"] == "live_verified":
            out["host_discovered"] = "implied by the live-verified claim (same file)"
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--scope", choices=sorted(install.SCOPES))
    c.add_argument("--dest")
    c.add_argument("--bundle")
    c.add_argument("--project")
    c.add_argument("--home")
    c.add_argument("--grok-home")
    c.add_argument("--also", action="append", default=[], help="another skills folder to compare for duplicates")
    c.add_argument("--evidence")
    c.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        findings: list[Finding] = []
        scope = None
        if a.bundle:
            if a.scope or a.dest:
                raise cl.ConnectError("--bundle cannot be combined with --scope or --dest")
            findings += check_bundle(Path(a.bundle))
            target = a.bundle
        else:
            dest, scope = install.resolve_dest(a.scope, a.dest, a.project, a.home, a.grok_home)
            findings += check_skills_dir(dest, [Path(x) for x in a.also], managed=True)
            target = str(dest)
            if scope == "custom":
                scope = None
        findings += check_environment()
        evidence = None
        if a.evidence:
            evidence, ef = read_evidence(Path(a.evidence))
            findings += ef
        levels = levels_reached(findings, scope, evidence)
        errors = sum(1 for x in findings if x.level == "error")
        if a.json:
            print(json.dumps({"target": target, "levels": {LEVEL_NAMES[k]: v for k, v in levels.items()},
                              "findings": [x.as_dict() for x in findings], "errors": errors}, indent=2))
        else:
            print(f"Titan Doctor: {target}")
            for x in findings:
                print(f"  [{x.level}] {x.message}")
                if x.level != "info" or x.hint:
                    if x.impact:
                        print(f"         impact: {x.impact}" + (" (blocks operation)" if x.blocks else " (does not block)"))
                    if x.hint:
                        print(f"         next:   {x.hint}")
            print("Evidence (each level is separate; a file check never implies the last two):")
            for k, v in levels.items():
                print(f"  {LEVEL_NAMES[k]:24} {v}")
            warns = sum(1 for x in findings if x.level == "warn")
            print((f"{errors} error(s), {warns} warning(s)." if errors else "No errors found" + (f", {warns} warning(s)." if warns else "."))
                  + " Doctor is read-only: it changed nothing.")
        return 3 if errors else 0
    except cl.ConnectError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
