#!/usr/bin/env python3
"""Build and validate TitanSkills distributions from the canonical `skills/` tree.

    package.py list
    package.py build DIST --out DIR [--skills a,b] [--with-uses] [--zip FILE]
    package.py validate DIR

DIST is one of: agent-plugin, native-plugin, marketplace, skills, bot-kit.
Output is deterministic: sorted files, no timestamps, no absolute paths.
Standard library only; no network; nothing is published or installed.
Exit codes: 0 ok, 1 error or invalid package, 2 usage.
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import connect_lib as cl  # noqa: E402
import validate_skills  # noqa: E402

DISTRIBUTIONS = {
    "agent-plugin": "Portable Agent Plugin: plugin.json + skills/ (Agent Plugins open standard)",
    "native-plugin": "Grok Build Plugin: .cursor-plugin/plugin.json + skills/ + commands/",
    "marketplace": "Repository for a Grok Build marketplace: marketplace.json + the native plugin (not submitted)",
    "skills": "Plain skill folders to copy or install into a skills directory",
    "bot-kit": "Grok Bot: text briefs for creating reusable skills, plus a Build handoff template",
}
BOT_MODULES_DIR = cl.ROOT / "adapters" / "grok-bot" / "modules"
BOT_HANDOFF = cl.ROOT / "adapters" / "grok-bot" / "handoff-template.md"
COMMANDS_DIR = cl.ROOT / "adapters" / "grok-build" / "commands"
NOTICES = cl.ROOT / "THIRD_PARTY_NOTICES.md"
BOT_NOTICES = """# Third-party notices

This kit contains no third-party code, text, data, fonts or images. Every brief is original project material
under the MIT license (see LICENSE). The full notices for the source repository are in its THIRD_PARTY_NOTICES.md.
"""


def dumps(doc: object) -> bytes:
    return (json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def select_skills(skills_root: Path, wanted: list[str] | None, with_uses: bool, cfg: dict
                  ) -> tuple[dict[str, dict[str, bytes]], list[str]]:
    """Return ({skill: {rel: bytes}}, notes) for the chosen skills."""
    available = cl.discover_skill_names(skills_root)
    chosen = list(available) if not wanted else list(dict.fromkeys(wanted))
    for n in chosen:
        if n not in available:
            raise cl.ConnectError(f"unknown skill: {n} (available: {', '.join(available)})")
    all_files = {n: cl.collect_skill_files(skills_root / n, cfg) for n in chosen}
    if with_uses:
        extra = {s for sibs in cl.sibling_uses(all_files).values() for s in sibs} - set(chosen)
        for n in sorted(extra & set(available)):
            all_files[n] = cl.collect_skill_files(skills_root / n, cfg)
    _, notes = cl.check_sibling_references(all_files)
    return all_files, notes


def _readme(kind: str, cfg: dict, skills: list[str]) -> bytes:
    where = {
        "agent-plugin": "Install through a host's Agent Plugins support, or copy `skills/*` into a skills folder.",
        "native-plugin": "Install through the Grok Build Customize page (Agents Window) as a plugin or marketplace entry.",
    }[kind]
    text = f"""# TitanSkills {cfg['version']} ({kind})

Independent community project; not affiliated with or endorsed by xAI or SpaceXSI.
Same model. Greater power.

Skills: {', '.join(skills)}.

{where} Load **one** TitanSkills distribution at a time: installing this and the
same skills from another folder can list each skill twice.

Status: static validation only. This package has not been installed into a live
Grok host by this project. See `docs/compatibility-matrix.md` in the source
repository for what is documented and what is verified.

License: MIT (see LICENSE). Source: {cfg['repository']}
"""
    return text.encode("utf-8")


def build_tree(dist: str, skills: dict[str, dict[str, bytes]], cfg: dict) -> dict[str, bytes]:
    """Return {relative output path: bytes} for a distribution (no inventory yet)."""
    if dist not in DISTRIBUTIONS or dist == "bot-kit":
        raise cl.ConnectError(f"cannot build {dist!r} this way")
    license_bytes = (cl.ROOT / "LICENSE").read_bytes()
    names = sorted(skills)
    tree: dict[str, bytes] = {"LICENSE": license_bytes, "THIRD_PARTY_NOTICES.md": NOTICES.read_bytes()}
    for n in names:
        for rel, data in skills[n].items():
            tree[f"skills/{n}/{rel}"] = data
    if dist == "skills":
        return tree
    base = {"description": cfg["description"], "version": cfg["version"], "author": cfg["author"],
            "repository": cfg["repository"], "homepage": cfg["repository"], "license": cfg["license"],
            "keywords": cfg["keywords"], "name": cfg["name"]}
    commands = {f"commands/{p.name}": p.read_bytes() for p in sorted(COMMANDS_DIR.glob("*.md"))}
    if dist == "agent-plugin":
        tree["plugin.json"] = dumps({"$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json", **base})
        tree["README.md"] = _readme("agent-plugin", cfg, names)
        return tree
    native = dict(tree)
    native[".cursor-plugin/plugin.json"] = dumps(base)
    native.update(commands)
    native["README.md"] = _readme("native-plugin", cfg, names)
    if dist == "native-plugin":
        return native
    out = {f"{cfg['name']}/{k}": v for k, v in native.items()}
    out[".cursor-plugin/marketplace.json"] = dumps({
        "name": cfg["marketplace"]["name"], "owner": cfg["marketplace"]["owner"],
        "metadata": {"description": cfg["description"], "version": cfg["version"]},
        "plugins": [{"name": cfg["name"], "source": cfg["name"], "description": cfg["description"],
                     "version": cfg["version"], "license": cfg["license"], "keywords": cfg["keywords"],
                     "repository": cfg["repository"]}],
    })
    out["LICENSE"] = license_bytes
    out["THIRD_PARTY_NOTICES.md"] = NOTICES.read_bytes()
    return out


def render_bot_module(mod: dict) -> str:
    def bullets(items: list[str]) -> str:
        return "\n".join(f"- {i}" for i in items)
    steps = "\n".join(f"{n}. {s}" for n, s in enumerate(mod["procedure"], 1))
    return f"""# {mod['title']}

Paste the request below into a chat with your Bot. Review the skill it saves
before relying on it.

---

Save the process below as a skill called "{mod['title']}". Include the sections
as written. Do not add tools or data sources I have not connected.

**When to use it:** {mod['when_to_use']}

**Required inputs:** {mod['inputs']}

**Procedure:**
{steps}

**How to validate the result:**
{bullets(mod['validation'])}

**What to return:** {mod['outputs']}

**If something fails:**
{bullets(mod['failure_handling'])}

**When to stop:**
{bullets(mod['stop_conditions'])}

**What requires my approval:**
{bullets(mod['approvals'])}
"""


def load_bot_modules() -> list[dict]:
    mods = []
    for p in sorted(BOT_MODULES_DIR.glob("*.json")):
        try:
            mods.append(json.loads(p.read_text(encoding="utf-8")))
        except ValueError as exc:
            raise cl.ConnectError(f"{p.name}: invalid JSON: {exc}") from exc
    return mods


BOT_REQUIRED = ("id", "title", "derived_from", "when_to_use", "inputs", "procedure", "validation", "outputs",
                "failure_handling", "stop_conditions", "approvals", "limitations")
BOT_FORBIDDEN = ("SKILL.md", "references/", "scripts/", ".py", "python", "../", "registry.json", "node ",
                 "playwright", "/home/", "claude.ai/code")
BOT_MAX_WORDS = 420


def validate_bot_module(mod: dict, skills_root: Path | None = None) -> tuple[list[str], list[str]]:
    errs: list[str] = []
    warns: list[str] = []
    missing = [k for k in BOT_REQUIRED if k not in mod]
    if missing:
        return [f"{mod.get('id', '?')}: missing keys: {', '.join(missing)}"], warns
    mid = mod["id"]
    if not cl.SKILL_NAME_RE.match(mid):
        errs.append(f"{mid}: id must be kebab-case")
    text = render_bot_module(mod)
    words = len(text.split())
    if words > BOT_MAX_WORDS + 120:
        errs.append(f"{mid}: {words} words is too long for a Bot instruction block")
    body_words = sum(len(str(mod[k]).split()) for k in BOT_REQUIRED if k not in ("id", "title", "derived_from", "limitations"))
    if body_words > BOT_MAX_WORDS:
        errs.append(f"{mid}: {body_words} instruction words (limit {BOT_MAX_WORDS})")
    low = json.dumps(mod, ensure_ascii=False)
    for bad in BOT_FORBIDDEN:
        if bad.lower() in low.lower():
            errs.append(f"{mid}: mentions {bad!r}; a Bot cannot read local files or run local scripts")
    if not mod["approvals"] or not any("approv" in a.lower() for a in mod["approvals"]):
        errs.append(f"{mid}: approvals must state what needs the user's approval")
    if any(w in low.lower() for w in ("verified on grok", "live-verified", "one-click")):
        errs.append(f"{mid}: makes a compatibility claim the project cannot support")
    if len(mod["procedure"]) > 12:
        errs.append(f"{mid}: procedure has more than 12 steps")
    if skills_root:
        for s in mod["derived_from"]:
            f = skills_root / s / "SKILL.md"
            if not f.is_file():
                errs.append(f"{mid}: derived_from {s} does not exist")
            else:
                want = mod.get("source_sha256", {}).get(s)
                if want and want != cl.sha256_file(f):
                    warns.append(f"{mid}: {s}/SKILL.md changed since this module was reviewed; re-check it")
    return errs, warns


def build_bot_kit(cfg: dict) -> dict[str, bytes]:
    mods = load_bot_modules()
    tree: dict[str, bytes] = {"LICENSE": (cl.ROOT / "LICENSE").read_bytes(), "THIRD_PARTY_NOTICES.md": BOT_NOTICES.encode("utf-8")}
    index = []
    for m in mods:
        errs, _ = validate_bot_module(m, cl.SKILLS_DIR)
        if errs:
            raise cl.ConnectError("; ".join(errs))
        tree[f"modules/{m['id']}.md"] = render_bot_module(m).encode("utf-8")
        index.append({"id": m["id"], "title": m["title"], "derived_from": m["derived_from"],
                      "limitations": m["limitations"]})
    tree["handoff-template.md"] = BOT_HANDOFF.read_bytes()
    tree["INDEX.json"] = dumps({"version": cfg["version"], "modules": index})
    tree["README.md"] = f"""# TitanSkills Bot kit {cfg['version']}

Independent community project; not affiliated with or endorsed by xAI or SpaceXSI.

Grok Bot saves skills from written instructions or a completed task (documented
at docs.grok.com/grok-bot/skills-routines-and-automations). It has no
documented way to import a SKILL.md file or a plugin, so this kit is **text you
paste into a chat**. Nothing here installs anything.

1. Pick one module from `modules/` (do not paste them all at once).
2. Paste it into a chat with your Bot and let the Bot save the skill.
3. Open the saved skill, check it says what you expect, and test it on a safe example.
4. Ask the Bot for the skill by name when you need it.

`handoff-template.md` is a structure for passing build requirements to a Grok
Build Cloud Agent. Whether a Cloud Agent has TitanSkills depends on whether the
target repository contains it; Bot skills are not documented to transfer.

Status: not tested in a live Grok Bot by this project.
""".encode("utf-8")
    return tree


def inventory_for(dist: str, tree: dict[str, bytes], cfg: dict, skills: list[str]) -> dict:
    return {"schema": "groktitan-package/1", "name": cfg["name"], "version": cfg["version"],
            "distribution": dist, "skills": skills,
            "files": [{"path": p, "sha256": cl.sha256_bytes(d), "size": len(d)} for p, d in sorted(tree.items())]}


def write_tree(out: Path, tree: dict[str, bytes]) -> None:
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise cl.ConnectError(f"output folder exists and is not empty: {out}")
    for rel, data in sorted(tree.items()):
        if not cl.is_safe_relpath(rel):
            raise cl.ConnectError(f"unsafe output path: {rel!r}")
        target = out / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def make_zip(tree: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for rel, data in sorted(tree.items()):
            info = zipfile.ZipInfo(rel, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, data)
    return buf.getvalue()


def build(dist: str, skills_root: Path, wanted: list[str] | None, with_uses: bool) -> tuple[dict[str, bytes], list[str], list[str]]:
    """Return (full tree including inventory, skill names, notes)."""
    cfg = cl.load_config()
    if dist == "bot-kit":
        tree = build_bot_kit(cfg)
        names = [m["id"] for m in load_bot_modules()]
    else:
        files, notes = select_skills(skills_root, wanted, with_uses, cfg)
        names = sorted(files)
        tree = build_tree(dist, files, cfg)
        inv = inventory_for(dist, tree, cfg, names)
        tree[cl.INVENTORY_NAME] = dumps(inv)
        return tree, names, notes
    tree[cl.INVENTORY_NAME] = dumps(inventory_for(dist, tree, cfg, names))
    return tree, names, []


# ----------------------------------------------------------------- validation

def validate_package(root: Path) -> tuple[list[str], list[str]]:
    """Validate a built distribution folder. Returns (errors, warnings)."""
    errs: list[str] = []
    warns: list[str] = []
    cfg = cl.load_config()
    inv_path = root / cl.INVENTORY_NAME
    if not inv_path.is_file():
        return [f"{cl.INVENTORY_NAME} not found: not a TitanSkills package"], warns
    try:
        inv = json.loads(inv_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        return [f"inventory is not valid JSON: {exc}"], warns
    if not isinstance(inv, dict) or inv.get("schema") != "groktitan-package/1" or not isinstance(inv.get("files"), list):
        return ["inventory has an unknown schema"], warns
    dist = inv.get("distribution")
    if not isinstance(dist, str) or not isinstance(inv.get("version"), str):
        return ["inventory distribution and version must be strings"], warns
    listed: dict[str, str] = {}
    for f in inv["files"]:
        p = f.get("path") if isinstance(f, dict) else None
        if not isinstance(p, str) or not cl.is_safe_relpath(p):
            errs.append(f"unsafe or malformed inventory path: {p!r}")
            continue
        if p in listed:
            errs.append(f"duplicate inventory entry: {p}")
        sha = f.get("sha256")
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
            errs.append(f"malformed checksum for {p}")
            sha = ""
        listed[p] = sha
    total = 0
    on_disk: set[str] = set()
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if path.is_symlink():
            errs.append(f"symlink in package: {rel}")
        elif path.is_file() and rel != cl.INVENTORY_NAME:
            on_disk.add(rel)
            total += path.stat().st_size
    for rel in sorted(set(listed) - on_disk):
        errs.append(f"listed but missing: {rel}")
    for rel in sorted(on_disk - set(listed)):
        errs.append(f"present but not in the inventory: {rel}")
    for rel in sorted(set(listed) & on_disk):
        if cl.sha256_file(root / rel) != listed[rel]:
            errs.append(f"checksum mismatch: {rel}")
    errs += [f"names differ only by case: {c}" for c in cl.case_collisions(sorted(on_disk))]
    errs += cl.portable_path_problems(sorted(on_disk))
    for rel in sorted(on_disk):
        if cl.excluded(rel, cfg) and rel != "LICENSE":
            errs.append(f"development or private file in package: {rel}")
    if total > cfg["max_package_bytes"]:
        errs.append(f"package is {total} bytes (limit {cfg['max_package_bytes']})")
    if dist == "bot-kit":
        errs += _validate_bot_kit(root, warns)
        return errs, warns
    plugin_roots = _plugin_roots(root, dist)
    for pr in plugin_roots:
        errs += _validate_plugin_root(root, pr, dist, inv, warns)
    if dist in ("agent-plugin", "native-plugin", "marketplace", "skills"):
        skills = _load_skills(root, plugin_roots[0] if plugin_roots else "")
        if not skills:
            errs.append("no skills found in the package")
        errs += _validate_skills(root, plugin_roots[0] if plugin_roots else "", skills, inv, warns)
    if dist == "marketplace":
        mp = root / ".cursor-plugin" / "marketplace.json"
        try:
            doc = json.loads(mp.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            errs.append(f"marketplace.json unreadable: {exc}")
        else:
            errs += cl.validate_marketplace_manifest(doc, lambda s: (root / s / ".cursor-plugin" / "plugin.json").is_file())
    return errs, warns


def _plugin_roots(root: Path, dist: str) -> list[str]:
    if dist == "marketplace":
        return [p.parent.parent.relative_to(root).as_posix() for p in sorted(root.glob("*/.cursor-plugin/plugin.json"))]
    return [""]


def _prefix(pr: str) -> str:
    return f"{pr}/" if pr else ""


def _validate_plugin_root(root: Path, pr: str, dist: str, inv: dict, warns: list[str]) -> list[str]:
    errs: list[str] = []
    base = root / pr if pr else root
    portable = base / "plugin.json"
    native = base / ".cursor-plugin" / "plugin.json"
    if portable.exists() and native.exists():
        errs.append("both plugin.json and .cursor-plugin/plugin.json exist; a host could load the plugin twice")
    if dist == "agent-plugin":
        if not portable.is_file():
            return errs + ["plugin.json missing"]
        try:
            errs += cl.validate_agent_plugin_manifest(json.loads(portable.read_text(encoding="utf-8")))
        except ValueError as exc:
            errs.append(f"plugin.json is not valid JSON: {exc}")
    elif dist in ("native-plugin", "marketplace"):
        if not native.is_file():
            return errs + [".cursor-plugin/plugin.json missing"]
        try:
            doc = json.loads(native.read_text(encoding="utf-8"))
        except ValueError as exc:
            return errs + [f".cursor-plugin/plugin.json is not valid JSON: {exc}"]
        errs += cl.validate_native_plugin_manifest(doc)
        if doc.get("version") != inv.get("version"):
            errs.append("plugin version differs from the package version")
        cmds = sorted((base / "commands").glob("*.md")) if (base / "commands").is_dir() else []
        for c in cmds:
            head = c.read_text(encoding="utf-8").split("---", 2)
            if len(head) < 3 or f"name: {c.stem}" not in head[1] or "description:" not in head[1]:
                errs.append(f"command {c.name} needs frontmatter with name matching the file and a description")
    if dist == "agent-plugin":
        try:
            if json.loads(portable.read_text(encoding="utf-8")).get("version") != inv.get("version"):
                errs.append("plugin version differs from the package version")
        except (OSError, ValueError):
            pass
    return errs


def _load_skills(root: Path, pr: str) -> dict[str, dict[str, bytes]]:
    sk = (root / pr / "skills") if pr else root / "skills"
    out: dict[str, dict[str, bytes]] = {}
    if not sk.is_dir():
        return out
    for d in sorted(sk.iterdir()):
        if d.is_dir() and not d.is_symlink():
            out[d.name] = {p.relative_to(d).as_posix(): p.read_bytes() for p in sorted(d.rglob("*")) if p.is_file() and not p.is_symlink()}
    return out


def _validate_skills(root: Path, pr: str, skills: dict[str, dict[str, bytes]], inv: dict, warns: list[str]) -> list[str]:
    errs: list[str] = []
    sk = (root / pr / "skills") if pr else root / "skills"
    if sorted(skills) != sorted(inv.get("skills", [])):
        errs.append("skills in the package differ from the inventory")
    for name, files in sorted(skills.items()):
        if "SKILL.md" not in files:
            errs.append(f"{name}: SKILL.md missing")
            continue
        if cl.read_skill_name(files["SKILL.md"].decode("utf-8", "replace")) != name:
            errs.append(f"{name}: frontmatter name does not match the folder")
        rep = validate_skills.validate_skill(sk / name, strict_spec=True)
        errs += [f"{name}: {e}" for e in rep.errors]
    e2, notes = cl.check_sibling_references(skills)
    errs += e2
    warns += notes
    errs += cl.check_markdown_links(skills)
    errs += [f"machine-specific absolute path in {h}" for h in cl.find_absolute_paths(skills)]
    return errs


def _validate_bot_kit(root: Path, warns: list[str]) -> list[str]:
    errs: list[str] = []
    mods = sorted((root / "modules").glob("*.md")) if (root / "modules").is_dir() else []
    if not mods:
        errs.append("no modules in the Bot kit")
    for m in mods:
        text = m.read_text(encoding="utf-8")
        words = len(text.split())
        if words > BOT_MAX_WORDS + 160:
            errs.append(f"{m.name}: {words} words is too long for a Bot instruction block")
        for bad in BOT_FORBIDDEN:
            if bad.lower() in text.lower():
                errs.append(f"{m.name}: mentions {bad!r}")
    return errs


# ------------------------------------------------------------------------ CLI

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    b = sub.add_parser("build")
    b.add_argument("dist", choices=sorted(DISTRIBUTIONS))
    b.add_argument("--out", required=True, help="empty or new folder to write")
    b.add_argument("--skills", help="comma-separated skill names (default: all)")
    b.add_argument("--with-uses", action="store_true", help="also include sibling skills the chosen ones mention")
    b.add_argument("--zip", help="also write a deterministic zip to this file")
    b.add_argument("--skills-root", default=str(cl.SKILLS_DIR), help=argparse.SUPPRESS)
    v = sub.add_parser("validate")
    v.add_argument("path")
    v.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "list":
            for k, d in DISTRIBUTIONS.items():
                print(f"{k:14} {d}")
            return 0
        if args.cmd == "build":
            wanted = [s for s in (args.skills or "").split(",") if s] or None
            if wanted and args.dist == "bot-kit":
                raise cl.ConnectError("--skills does not apply to bot-kit")
            tree, names, notes = build(args.dist, Path(args.skills_root), wanted, args.with_uses)
            out = Path(args.out)
            write_tree(out, tree)
            errs, warns = validate_package(out)
            for n in dict.fromkeys(notes + warns):
                print(f"note: {n}")
            if errs:
                for e in errs:
                    print(f"error: {e}", file=sys.stderr)
                return 1
            if args.zip:
                Path(args.zip).write_bytes(make_zip(tree))
            print(f"built {args.dist} ({len(tree)} files, {len(names)} items) in {out}")
            return 0
        errs, warns = validate_package(Path(args.path))
        if args.json:
            print(json.dumps({"errors": errs, "warnings": warns, "ok": not errs}, indent=2))
        else:
            for w in warns:
                print(f"note: {w}")
            for e in errs:
                print(f"error: {e}")
            print("package OK" if not errs else f"{len(errs)} error(s)")
        return 1 if errs else 0
    except cl.ConnectError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
