#!/usr/bin/env python3
"""Local release preparation for TitanSkills. Nothing is published, uploaded, tagged or pushed.

    release.py plan                    show the version, source revision and what a build would produce
    release.py check [--json]          run the local release gates that need no build output
    release.py build --out DIR         write one zip per distribution, SHA256SUMS and release-manifest.json
    release.py verify DIR [--json]     check a build folder against its manifest
    release.py rehearse                build twice into temporary folders, compare every byte, then verify

The canonical version is `version` in distribution/connect.json. Artifacts are deterministic: sorted entries,
fixed timestamps, no absolute paths, no build time. A checksum tells you the bytes match an expected value; it
does not tell you who produced them. These artifacts are UNSIGNED (docs/provenance.md).

Remote CI and live Grok checks are reported as "not-run". They are never counted as passed.
Exit codes: 0 no failed gate, 1 a gate failed or the input is invalid, 2 usage.
Standard library only, no network.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shlex
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import connect_lib as cl  # noqa: E402
import package  # noqa: E402

ROOT = cl.ROOT
GUIDE_PATH = ROOT / "distribution" / "guide.json"
MANIFEST_NAME = "release-manifest.json"
SUMS_NAME = "SHA256SUMS"
SCHEMA = "groktitan-release/1"
MAX_MANIFEST = 1 << 20
MAX_ZIP_MEMBERS = 2000
MAX_ZIP_BYTES = 16 << 20
PYTHON_NOTE = "Python 3.11 or newer for the helper scripts (tested on 3.11, 3.12 and 3.13 on Linux only)"
CHECKSUM_NOTE = ("A checksum shows that bytes equal an expected value you obtained from a source you trust. "
                 "It does not show who built them, and it does not protect against a publisher who controls both.")


def load_guide() -> dict:
    return json.loads(GUIDE_PATH.read_text(encoding="utf-8"))


def version() -> str:
    v = cl.load_config()["version"]
    if not cl.is_semver(v):
        raise cl.ConnectError(f"version {v!r} in distribution/connect.json is not a Semantic Versioning string")
    return v


def artifact_name(ver: str, dist: str) -> str:
    return f"titanskills-{ver}-{dist}.zip"


# ------------------------------------------------------------------ source

def source_state() -> dict:
    """Revision and cleanliness through the repository's one sanctioned git launcher. 'unknown' when unavailable."""
    try:
        from benchmarks.harness import procs
        rev = procs.git(ROOT, "rev-parse", "HEAD")
        status = procs.git(ROOT, "status", "--porcelain")
    except (ImportError, ValueError, OSError):
        rev = status = None
    if not rev or not re.fullmatch(r"[0-9a-f]{40}", rev):
        return {"revision": "unknown", "state": "unknown"}
    return {"revision": rev, "state": "unknown" if status is None else ("clean" if not status else "uncommitted-changes")}


# ------------------------------------------------------------------- build

def build_all() -> dict[str, tuple[dict[str, bytes], list[str]]]:
    """{dist: (tree, skill names)} for every distribution, built in memory from the canonical source."""
    out = {}
    for dist in sorted(package.DISTRIBUTIONS):
        tree, names, _notes = package.build(dist, cl.SKILLS_DIR, None, False)
        out[dist] = (tree, names)
    return out


def tree_digest(tree: dict[str, bytes]) -> str:
    h = hashlib.sha256()
    for rel, data in sorted(tree.items()):
        h.update(rel.encode("utf-8") + b"\0" + hashlib.sha256(data).digest())
    return h.hexdigest()


def sha256_file_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def manifest_for(artifacts: list[dict], ver: str, src: dict) -> dict:
    cfg = cl.load_config()
    return {
        "schema": SCHEMA, "project": "TitanSkills", "version": ver, "maturity": cfg.get("maturity", "unspecified"),
        "independent_project": "Community project. Not affiliated with or endorsed by xAI or SpaceXSI.",
        "license": cfg["license"],
        "source": src,
        "build": {"procedure": "python3 tools/release.py build", "deterministic": True, "timestamps": "none",
                  "requires": PYTHON_NOTE},
        "signing": {"status": "unsigned",
                    "note": "No signature exists for these files. The checksums are not an authentication of the publisher."},
        "checksum_note": CHECKSUM_NOTE,
        "validation": {"static_and_local_only": True, "live_grok_verified": False, "remote_ci_result": "none",
                       "platforms_tested": ["linux"], "platforms_untested": ["windows", "macos"]},
        "artifacts": artifacts,
    }


def build(out: Path) -> dict:
    ver = version()
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise cl.ConnectError(f"output folder exists and is not empty: {out}")
    guide = load_guide()["distributions"]
    built = build_all()
    out.mkdir(parents=True, exist_ok=True)
    arts = []
    for dist, (tree, names) in sorted(built.items()):
        data = package.make_zip(tree)
        name = artifact_name(ver, dist)
        (out / name).write_bytes(data)
        arts.append({"file": name, "distribution": dist, "title": guide[dist]["title"], "size": len(data),
                     "sha256": sha256_file_bytes(data), "files": len(tree), "items": names if dist != "bot-kit" else names,
                     "intended_environment": guide[dist]["environment"], "validation": guide[dist]["validation"],
                     "known_limitations": guide[dist]["limitations"], "signing": "unsigned"})
    manifest = manifest_for(arts, ver, source_state())
    (out / MANIFEST_NAME).write_bytes(package.dumps(manifest))
    (out / SUMS_NAME).write_text("".join(f"{a['sha256']}  {a['file']}\n" for a in arts), encoding="utf-8")
    return manifest


# ------------------------------------------------------------------ verify

def _zip_tree(path: Path, errs: list[str]) -> dict[str, bytes] | None:
    try:
        with zipfile.ZipFile(path) as z:
            infos = z.infolist()
            if len(infos) > MAX_ZIP_MEMBERS or sum(i.file_size for i in infos) > MAX_ZIP_BYTES:
                errs.append(f"{path.name}: too many or too large entries to check safely")
                return None
            tree: dict[str, bytes] = {}
            for i in infos:
                if i.is_dir():
                    continue
                if not cl.is_safe_relpath(i.filename):
                    errs.append(f"{path.name}: unsafe entry name {i.filename!r}")
                    return None
                if i.filename in tree:
                    errs.append(f"{path.name}: duplicate entry {i.filename}")
                tree[i.filename] = z.read(i)
            return tree
    except (zipfile.BadZipFile, OSError) as exc:
        errs.append(f"{path.name}: not a readable zip ({exc})")
        return None


def verify(root: Path) -> tuple[list[str], list[str]]:
    """Check a build folder. Returns (errors, notes). Reads files only; nothing is executed or extracted to disk."""
    errs: list[str] = []
    notes: list[str] = []
    mp = root / MANIFEST_NAME
    if not root.is_dir() or not mp.is_file() or mp.is_symlink():
        return [f"{MANIFEST_NAME} not found in {root}"], notes
    if mp.stat().st_size > MAX_MANIFEST:
        return [f"{MANIFEST_NAME} is unreasonably large"], notes
    try:
        m = json.loads(mp.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        return [f"{MANIFEST_NAME} is not valid JSON: {exc}"], notes
    if not isinstance(m, dict) or m.get("schema") != SCHEMA or not isinstance(m.get("artifacts"), list):
        return [f"{MANIFEST_NAME} has an unknown schema"], notes
    ver = m.get("version")
    if not cl.is_semver(ver):
        errs.append(f"manifest version {ver!r} is not a Semantic Versioning string")
    listed: dict[str, dict] = {}
    for a in m["artifacts"]:
        name = a.get("file") if isinstance(a, dict) else None
        if not isinstance(name, str) or "/" in name or "\\" in name or name.startswith("."):
            errs.append(f"malformed artifact file name: {name!r}")
            continue
        if name in listed:
            errs.append(f"duplicate manifest entry: {name}")
            continue
        listed[name] = a
        sha = a.get("sha256")
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
            errs.append(f"malformed checksum for {name}")
        if isinstance(ver, str) and ver not in name:
            errs.append(f"{name} does not carry the manifest version {ver}")
        if a.get("signing") != "unsigned":
            errs.append(f"{name}: only 'unsigned' is a valid signing status until signatures exist and are verified")
    present = {p.name for p in root.iterdir() if p.is_file() or p.is_symlink()}
    for n in sorted(present - set(listed) - {MANIFEST_NAME, SUMS_NAME}):
        errs.append(f"unexpected file not in the manifest: {n}")
    for n, a in sorted(listed.items()):
        p = root / n
        if not p.is_file() or p.is_symlink():
            errs.append(f"listed but missing: {n}")
            continue
        data = p.read_bytes()
        if len(data) != a.get("size"):
            errs.append(f"size differs from the manifest: {n}")
        if sha256_file_bytes(data) != a.get("sha256"):
            errs.append(f"checksum mismatch: {n}")
            continue
        tree = _zip_tree(p, errs)
        if tree is not None:
            inv = tree.get(cl.INVENTORY_NAME)
            try:
                invd = json.loads(inv) if inv else None
            except ValueError:
                invd = None
            if not isinstance(invd, dict):
                errs.append(f"{n}: package inventory missing or unreadable")
            else:
                if invd.get("version") != ver:
                    errs.append(f"{n}: inner package version {invd.get('version')!r} differs from the manifest version")
                if invd.get("distribution") != a.get("distribution"):
                    errs.append(f"{n}: inner distribution differs from the manifest")
            for need in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
                if need not in tree and not any(k.endswith("/" + need) or k == need for k in tree):
                    errs.append(f"{n}: {need} is missing")
    sums = root / SUMS_NAME
    if not sums.is_file():
        errs.append(f"{SUMS_NAME} is missing")
    else:
        got: dict[str, str] = {}
        for line in sums.read_text(encoding="utf-8").splitlines():
            parts = line.split("  ", 1)
            if len(parts) != 2:
                errs.append(f"malformed {SUMS_NAME} line: {line[:60]!r}")
                continue
            if parts[1] in got:
                errs.append(f"duplicate {SUMS_NAME} entry: {parts[1]}")
            got[parts[1]] = parts[0]
        for n, a in listed.items():
            if got.get(n) != a.get("sha256"):
                errs.append(f"{SUMS_NAME} disagrees with the manifest for {n}")
        for n in sorted(set(got) - set(listed)):
            errs.append(f"{SUMS_NAME} lists a file that the manifest does not: {n}")
    notes.append("signing: unsigned; " + CHECKSUM_NOTE)
    return errs, notes


# ------------------------------------------------------------------ gates

class Gate:
    def __init__(self, gid: str, title: str, status: str, detail: str = "") -> None:
        self.gid, self.title, self.status, self.detail = gid, title, status, detail

    def as_dict(self) -> dict:
        return {"id": self.gid, "title": self.title, "status": self.status, "detail": self.detail}


LINK = re.compile(r"(?<!\!)\[[^\]]*\]\(([^)\s]+)\)")
PLACEHOLDER = re.compile(r"[<>]|/path/to|\.\.\.|\bDIR\b|\bFILE\b|\bPAGE\b|\bTASK\b|\bWORKDIR\b|\bKIND\b|\bCHECK\b|\bNAME\b|\bDIST\b|\bOLD\b|\bBUILT_PACKAGE_DIR\b|\bSKILLS_DIR\b|\bM\b|\bP\b|\bT\b")


def doc_files() -> list[Path]:
    keep = [ROOT / n for n in ("README.md", "CONTRIBUTING.md", "SECURITY.md", "COMPATIBILITY.md", "CHANGELOG.md", "ROADMAP.md")]
    keep += sorted((ROOT / "docs").glob("*.md")) + sorted((ROOT / "docs" / "installation").glob("*.md"))
    return [p for p in keep if p.is_file()]


def _script_text(script: Path) -> str:
    text = script.read_text(encoding="utf-8", errors="replace")
    extra = ""
    if script.name == "titan_eval.py":
        extra = "".join(p.read_text(encoding="utf-8", errors="replace") for p in (ROOT / "benchmarks" / "harness").glob("*.py"))
    return text + extra


def doc_command_problems(stats: dict | None = None) -> list[str]:
    """Documented `python3 path/to.py --flag` lines must name a script that exists and flags it defines.

    Lines with placeholders (<dir>, /path/to, ...) are skipped. This does not run anything.
    """
    out: list[str] = []
    for f in doc_files():
        rel = f.relative_to(ROOT).as_posix()
        in_fence = capture = False
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip().startswith("```"):
                in_fence = not in_fence
                capture = in_fence and line.strip()[3:].strip() in ("bash", "sh", "shell")
                continue
            if not capture:
                continue
            cmd = re.sub(r"\s+#.*$", "", line.strip()).lstrip("$ ")
            if not cmd or cmd.startswith("#") or PLACEHOLDER.search(cmd) or "|" in cmd.split(" ", 2)[0]:
                continue
            try:
                toks = shlex.split(cmd)
            except ValueError:
                continue
            if len(toks) < 2 or toks[0] not in ("python3", "python", "node") or not re.search(r"\.(py|mjs)$", toks[1]):
                continue
            script = ROOT / toks[1]
            if stats is not None:
                stats["checked"] = stats.get("checked", 0) + 1
            if not script.is_file():
                out.append(f"{rel}:{n}: script not found: {toks[1]}")
                continue
            text = _script_text(script)
            for t in toks[2:]:
                if t.startswith("--") and t.split("=")[0] not in text:
                    out.append(f"{rel}:{n}: {toks[1]} defines no option {t.split('=')[0]}")
    return out


def doc_link_problems() -> list[str]:
    out: list[str] = []
    for f in doc_files():
        text = f.read_text(encoding="utf-8")
        text = re.sub(r"```.*?```", "", text, flags=re.S)
        for target in LINK.findall(text):
            if re.match(r"^[a-z][a-z0-9+.-]*:", target) or target.startswith("#"):
                continue
            path = target.split("#", 1)[0]
            if path and not (f.parent / path).exists():
                out.append(f"{f.relative_to(ROOT).as_posix()}: broken link {target}")
    return out


def run_checks() -> list[Gate]:
    gates: list[Gate] = []
    ver = version()
    problems = []
    for rel, needle in (("README.md", ver), ("CHANGELOG.md", f"[{ver}]"), (f"docs/release-notes-{ver}.md", ver),
                        ("docs/release-readiness.md", ver)):
        p = ROOT / rel
        if not p.is_file():
            problems.append(f"{rel} is missing")
        elif needle not in p.read_text(encoding="utf-8"):
            problems.append(f"{rel} does not mention {needle}")
    wd = ROOT / "docs" / "website-data.json"
    if wd.is_file():
        try:
            if json.loads(wd.read_text(encoding="utf-8")).get("project", {}).get("version") != ver:
                problems.append("docs/website-data.json carries a different version (regenerate with tools/website_data.py --write)")
        except ValueError:
            problems.append("docs/website-data.json is not valid JSON")
    gates.append(Gate("version", f"One canonical version ({ver}) used everywhere it is stated",
                      "fail" if problems else "pass", "; ".join(problems)))

    built = build_all()
    again = build_all()
    drift = [d for d in built if tree_digest(built[d][0]) != tree_digest(again[d][0])
             or package.make_zip(built[d][0]) != package.make_zip(again[d][0])]
    gates.append(Gate("reproducible", "Every distribution builds to identical bytes twice", "fail" if drift else "pass",
                      f"differs: {', '.join(drift)}" if drift else f"{len(built)} distributions, tree and zip digests equal"))

    lic = [d for d, (t, _) in built.items() if "LICENSE" not in t or "THIRD_PARTY_NOTICES.md" not in t]
    gates.append(Gate("licence", "LICENSE and THIRD_PARTY_NOTICES.md are in every distribution", "fail" if lic else "pass",
                      f"missing in: {', '.join(lic)}" if lic else ""))

    bad = []
    with tempfile.TemporaryDirectory() as td:
        for d, (t, _) in built.items():
            package.write_tree(Path(td) / d, t)
            errs, _w = package.validate_package(Path(td) / d)
            bad += [f"{d}: {e}" for e in errs]
    gates.append(Gate("package-valid", "Every distribution passes package validation (no private or development files, "
                      "checksums, case and Windows-name checks)", "fail" if bad else "pass", "; ".join(bad[:5])))

    stats: dict = {}
    cmds = doc_command_problems(stats)
    gates.append(Gate("doc-commands", "Documented python3/node commands name existing scripts and defined options",
                      "fail" if cmds else "pass", "; ".join(cmds[:6]) or f"{stats.get('checked', 0)} commands checked (placeholders skipped)"))
    links = doc_link_problems()
    gates.append(Gate("doc-links", "Relative links in the documentation resolve", "fail" if links else "pass", "; ".join(links[:6])))

    src = source_state()
    gates.append(Gate("source-clean", "Working tree matches the committed source",
                      {"clean": "pass", "uncommitted-changes": "fail"}.get(src["state"], "not-run"),
                      f"revision {src['revision'][:12]}, {src['state']}" + ("; commit first, artifacts must come from committed source"
                                                                              if src["state"] == "uncommitted-changes" else "")))
    gates.append(Gate("clean-clone", "Committed source reproduces all checks in a fresh clone", "not-run",
                      "run: python3 tools/clean_clone.py   (this command does not run it)"))
    gates.append(Gate("remote-ci", "A remote CI run passed", "not-run",
                      "no remote run has produced a result; local equivalents are not a remote result (docs/release-readiness.md)"))
    gates.append(Gate("live-grok", "Skills discovered and followed by a live Grok host", "not-run", "never verified by this project"))
    gates.append(Gate("signing", "Artifacts are signed and the signature verified", "not-run", "artifacts are unsigned (docs/provenance.md)"))
    return gates


def rehearse() -> tuple[list[str], dict[str, str]]:
    """Build twice into temporary folders; the folders must match byte for byte and verify cleanly."""
    errs: list[str] = []
    with tempfile.TemporaryDirectory() as td:
        a, b = Path(td) / "a", Path(td) / "b"
        build(a)
        build(b)
        names_a = sorted(p.name for p in a.iterdir())
        if names_a != sorted(p.name for p in b.iterdir()):
            errs.append("the two builds produced different file sets")
        sums: dict[str, str] = {}
        for n in names_a:
            da, db = (a / n).read_bytes(), (b / n).read_bytes()
            if da != db:
                errs.append(f"not reproducible: {n}")
            sums[n] = sha256_file_bytes(da)
        v_errs, _ = verify(a)
        errs += [f"verify: {e}" for e in v_errs]
    return errs, sums


# --------------------------------------------------------------------- CLI

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan")
    c = sub.add_parser("check")
    c.add_argument("--json", action="store_true")
    sub.add_parser("rehearse")
    b = sub.add_parser("build")
    b.add_argument("--out", required=True, help="new or empty folder")
    v = sub.add_parser("verify")
    v.add_argument("path")
    v.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "plan":
            ver, src = version(), source_state()
            print(f"TitanSkills {ver} ({cl.load_config().get('maturity', 'unspecified')})")
            print(f"Source: {src['revision']} ({src['state']})")
            print("Would write to --out DIR:")
            for d in sorted(package.DISTRIBUTIONS):
                print(f"  {artifact_name(ver, d)}")
            print(f"  {SUMS_NAME}, {MANIFEST_NAME}")
            print("Nothing is published, uploaded, tagged or signed. Run `check`, commit, then `build`.")
            return 0
        if a.cmd == "rehearse":
            errs, sums = rehearse()
            for n, h in sums.items():
                print(f"{h}  {n}")
            for e in errs:
                print(f"error: {e}")
            print("two builds are byte-identical and verify cleanly" if not errs else f"{len(errs)} problem(s)")
            return 1 if errs else 0
        if a.cmd == "check":
            gates = run_checks()
            if a.json:
                print(json.dumps({"version": version(), "gates": [g.as_dict() for g in gates]}, indent=2))
            else:
                for g in gates:
                    print(f"[{g.status:7}] {g.title}" + (f"\n          {g.detail}" if g.detail else ""))
                print("'not-run' is not a pass: those gates need a clean clone, a remote CI run, a live host or a signature.")
            return 1 if any(g.status == "fail" for g in gates) else 0
        if a.cmd == "build":
            m = build(Path(a.out))
            for art in m["artifacts"]:
                print(f"{art['sha256']}  {art['file']}  ({art['size']} bytes)")
            print(f"source {m['source']['revision'][:12]} ({m['source']['state']}); unsigned; manifest: {MANIFEST_NAME}")
            if m["source"]["state"] != "clean":
                print("note: source is not a clean commit; do not treat these as release artifacts")
            return 0
        errs, notes = verify(Path(a.path))
        if a.json:
            print(json.dumps({"ok": not errs, "errors": errs, "notes": notes}, indent=2))
        else:
            for e in errs:
                print(f"error: {e}")
            for n in notes:
                print(f"note: {n}")
            print("release folder OK (files match the manifest)" if not errs else f"{len(errs)} problem(s)")
        return 1 if errs else 0
    except cl.ConnectError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
