#!/usr/bin/env python3
"""Build and check the TitanSkills public website (static, standard library only).

    titan_site.py build [--out DIR]      write the static site (default: website/dist, which git ignores)
    titan_site.py check [--json]         build into a temporary folder and validate it (links, data, privacy, markup)

This tool never opens a socket. To preview over HTTP, serve the built folder with the standard library yourself,
bound to the loopback address (see website/README.md).

Everything on the site is generated from canonical sources in this repository: docs/website-data.json and
the files it is built from, the capability registry, tools/route.py and tools/context_plan.py (run in
process over fixed inputs), the engineering pattern index, the curated documentation and an in-memory
release build. Nothing is typed twice, so numbers cannot drift. No network access, no analytics, no
third-party code, no remote fonts. The site never downloads, installs or runs anything for a visitor.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import shutil
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import connect_lib as cl  # noqa: E402
import context_plan as cp  # noqa: E402
import package  # noqa: E402
import release  # noqa: E402
import route as router  # noqa: E402
import site_md  # noqa: E402
import site_pages as pages  # noqa: E402
import titan_registry as tr  # noqa: E402
import website_data  # noqa: E402

ROOT = cl.ROOT
SRC = ROOT / "website" / "src"
DEFAULT_OUT = ROOT / "website" / "dist"
CONFIG = ROOT / "website" / "site.json"
sys.path.insert(0, str(ROOT / "skills" / "titan-engineering" / "scripts"))
sys.path.insert(0, str(ROOT / "skills" / "titan-design" / "scripts"))
import contrast  # noqa: E402
import patterns as pattern_lib  # noqa: E402

GRID_COMPLEXITY = ("small", "moderate", "substantial")
GRID_RISK = ("low", "high")
GRID_QUALITY = ("standard", "premium")
CONTRAST_FIXTURES = [("#ECE8DC", "#0E0F0C"), ("#A9A596", "#0E0F0C"), ("#FF7A3D", "#0E0F0C"), ("#767676", "#FFFFFF"),
                     ("#777777", "#FFFFFF"), ("#0E0F0C", "#FF7A3D"), ("#FFFFFF", "#0000FF"), ("#808080", "#808080"),
                     ("#F00", "#FFF"), ("#1A1A1A80", "#FFFFFF"), ("#000000", "#FFFFFF"), ("#59A14F", "#1C1D19")]
PRIVATE_PATTERNS = [re.compile(p) for p in (r"/home/[a-z]", r"/root/", r"/tmp/claude", r"scratchpad/", r"/Users/[A-Za-z]", r"[A-Za-z]:\\\\Users",
                                             r"[\w.+-]+@[\w-]+\.(?:com|org|net|io)", r"gh[pousr]_[A-Za-z0-9]{20,}",
                                             r"AKIA[0-9A-Z]{16}", r"BEGIN [A-Z ]*PRIVATE KEY")]


class SiteError(Exception):
    """Raised when the site cannot be built from the canonical sources."""


def _load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def load_config() -> dict:
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    base = cfg.get("base_url", "")
    if base and not re.match(r"^https://[a-z0-9.-]+(/[\w./-]*)?$", base):
        raise SiteError("website/site.json base_url must be empty or an https URL you control")
    return cfg


# ---------------------------------------------------------------- data from canonical sources

def route_row(task: dict, reg: dict) -> dict:
    """tools/route.py, its phase plan and the context planner for one structured task (no specialist modes)."""
    r = router.route(task, reg)
    ph = router.phase_plan(r, reg)
    ctx = cp.plan({"id": "grid", "task": task}, reg, cl.SKILLS_DIR)["context"]
    s = r["strategy"]
    return {"profile": r["profile"], "planning": r["planning"], "rationale": r["rationale"],
            "primary": r["capabilities"]["primary"], "supporting": r["capabilities"]["supporting"],
            "load": r["load"], "on_demand": r["on_demand"],
            "checks": [[c["id"], c["level"], c["availability"]] for c in r["checks"]],
            "strategy": [s["primary"], s["also"], s["planning_artifact"], s["why"]],
            "phases": [[p["phase"], p["capabilities"], len(p["references_now"]), len(p["deferred_references"])]
                       for p in ph["phases"]],
            "refinement": r["refinement_passes"], "ceiling": r["completion_ceiling"],
            "initial": ctx["initial"]["est_tokens"], "expanded": ctx["expanded"]["est_tokens"]}


# Example requests for the walkthrough. The metadata is what a host agent might assign; the prompts come from
# docs/examples.md and docs/getting-started.md. Everything after the metadata is computed by route.py.
WALKTHROUGH = [
    ("typo", "Fix a typo in an error message", "Fix the typo in the \"Pasword is required\" error message.",
     {"category": "small-fix", "complexity": "small", "risk": "low"}),
    ("csv", "Add a feature", "Add CSV export to the reports page, with tests.",
     {"category": "feature", "complexity": "moderate", "risk": "low"}),
    ("bug", "Find a risky bug", "Totals are wrong when a discount and tax both apply. Find the cause and fix it.",
     {"category": "bugfix", "complexity": "moderate", "risk": "high"}),
    ("site", "Design a website", "Design a landing page for a small ceramics studio. Warm, tactile, no stock-startup look.",
     {"category": "ui-creation", "complexity": "substantial", "risk": "low", "quality_bar": "premium"}),
]


def walkthrough(reg: dict) -> list[dict]:
    return [{"id": i, "title": t, "prompt": prompt, "task": task, **route_row(task, reg)} for i, t, prompt, task in WALKTHROUGH]


def cli_sessions() -> list[dict]:
    """Run the real installer and doctor in-process in a temporary project and keep their output.

    Everything is written inside a temporary folder that is deleted afterwards; its path is shown as ~/my-project.
    """
    import contextlib
    import io
    import doctor
    import install

    steps = [("plan", "Preview", install.main, ["plan", "--scope", "terminal-project", "--project", "P"]),
             ("install", "Apply", install.main, ["install", "--scope", "terminal-project", "--project", "P", "--apply"]),
             ("doctor", "Check", doctor.main, ["check", "--scope", "terminal-project", "--project", "P"]),
             ("uninstall", "Remove", install.main, ["uninstall", "--scope", "terminal-project", "--project", "P", "--apply"])]
    script = {"plan": "tools/install.py", "install": "tools/install.py", "doctor": "tools/doctor.py", "uninstall": "tools/install.py"}
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        proj = Path(tmp) / "my-project"
        proj.mkdir()
        for key, title, fn, argv in steps:
            argv = [str(proj) if a == "P" else a for a in argv]
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                rc = fn(argv)
            if rc != 0:
                raise SiteError(f"captured {key} session failed with exit status {rc}")
            text = buf.getvalue().replace(str(proj), "~/my-project").replace(tmp, "~").rstrip()
            command = "python3 " + script[key] + " " + " ".join("~/my-project" if a == str(proj) else a for a in argv)
            out.append({"id": key, "title": title, "command": command, "output": text})
    return out


EXAMPLE_AREAS = ("Design", "Engineering", "Research", "Workflow", "Product")


def example_requests() -> list[dict]:
    """Rows of the example tables in docs/examples.md (intended workflow, not observed Grok output)."""
    rows, area = [], ""
    for line in (ROOT / "docs" / "examples.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            area = next((a for a in EXAMPLE_AREAS if line[3:].startswith(a)), "")
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("|") else []
        if area and len(cells) == 5 and cells[0] not in ("Goal",) and not set(cells[0]) <= set("-: "):
            rows.append({"area": area, "goal": cells[0], "prompt": cells[1].strip('"'), "profile": cells[2],
                         "workflow": cells[3], "verify": cells[4]})
    if len(rows) < 10:
        raise SiteError("docs/examples.md: expected its example tables")
    return rows


def route_grid(reg: dict) -> dict:
    """Run tools/route.py and the context planner over a fixed grid of structured inputs."""
    results, index = [], {}
    seen: dict[str, int] = {}
    for cat in reg["categories"]:
        for cx in GRID_COMPLEXITY:
            for risk in GRID_RISK:
                for q in GRID_QUALITY:
                    row = route_row({"category": cat, "complexity": cx, "risk": risk, "quality_bar": q}, reg)
                    key = json.dumps(row, sort_keys=True)
                    if key not in seen:
                        seen[key] = len(results)
                        results.append(row)
                    index[f"{cat}|{cx}|{risk}|{q}"] = seen[key]
    return {"results": results, "index": index}


def context_lab(reg: dict) -> list[dict]:
    specs = _load("benchmarks/context/routes.json")["routes"]
    targets = _load("benchmarks/context/thresholds.json")["targets"]
    base = _load("benchmarks/context/baseline-m08.json")
    base_routes = {r["id"]: r for r in (base.get("routes") if isinstance(base, dict) else base) or []}
    out = []
    for spec in specs:
        o = cp.plan(spec, reg, cl.SKILLS_DIR)
        att = o["attribution"]
        b = base_routes.get(o["id"], {})
        bctx = b.get("context", {}) if isinstance(b, dict) else {}
        out.append({
            "id": o["id"], "label": spec.get("label", o["id"]), "profile": o["profile"], "category": o["category"],
            "task": spec["task"], "capabilities": ["core", *o["capabilities"]["primary"], *o["capabilities"]["supporting"]],
            "discovery": o["context"]["discovery_L0"]["est_tokens"], "initial": o["context"]["initial"]["est_tokens"],
            "expanded": o["context"]["expanded"]["est_tokens"],
            "files_initial": o["context"]["unique_files_initial"], "files_expanded": o["context"]["unique_files_expanded"],
            "target": targets.get(o["id"]),
            "by_capability": {k: v["est_tokens"] for k, v in att["initial"]["by_capability"].items()},
            "deferred_by_capability": {k: v["est_tokens"] for k, v in att["deferred"]["by_capability"].items()},
            "required": [[f["file"], f["est_tokens"]] for f in o["required"]],
            "deferred": [[f["file"], f["est_tokens"]] for f in o["deferred"]],
            "phases": att["phases"],
            "baseline_m08": (bctx.get("initial") or {}).get("est_tokens"),
        })
    return out


def pattern_data() -> dict:
    pats, fms = pattern_lib.load()
    tags = sorted({t for p in pats for t in p["context"]["tags"]} | {t for f in fms for t in f["tags"]})
    sel = {}
    for t in tags:
        for risk in ("low", "medium", "high"):
            r = pattern_lib.select(pats, fms, [t], risk=risk)
            sel[f"{t}|{risk}"] = {"patterns": [[x["id"], x["why"]] for x in r["patterns"]],
                                  "failure_modes": [[x["id"], x["why"]] for x in r["failure_modes"]],
                                  "omitted": r["omitted"]}
    keep_p = ("id", "title", "problem", "approach", "common_mistakes", "verification", "not_when", "security")
    keep_f = ("id", "condition", "category", "symptom", "cause", "prevention", "verification", "min_risk")
    return {"tags": tags, "selections": sel, "note": pattern_lib.select(pats, fms, [])["note"],
            "patterns": {p["id"]: {k: p[k] for k in keep_p if k in p} for p in pats},
            "failure_modes": {f["id"]: {k: f[k] for k in keep_f if k in f} for f in fms}}


def contrast_parity() -> list[dict]:
    return [{"fg": fg, "bg": bg, "ratio": round(contrast.contrast_ratio(fg, bg), 6),
             **contrast.evaluate(contrast.contrast_ratio(fg, bg))} for fg, bg in CONTRAST_FIXTURES]


CORE_TOOLS = ("tools/route.py", "tools/context_plan.py", "tools/titan_registry.py")


def script_summaries(skill: str) -> list[dict]:
    out = []
    folder = cl.SKILLS_DIR / skill / "scripts"
    files = [ROOT / t for t in CORE_TOOLS] if skill == tr.HOME_SKILL else (sorted(folder.glob("*")) if folder.is_dir() else [])
    for f in files:
        if f.suffix not in (".py", ".mjs"):
            continue
        text = f.read_text(encoding="utf-8")
        m = re.search(r'"""(.*?)(?:\n\n|""")', text, re.S) or re.search(r"/\*\*?\s*(.*?)(?:\n\s*\*?\s*\n|\*/)", text, re.S)
        first = re.sub(r"\s+", " ", re.sub(r"^\s*\*\s?", "", m.group(1), flags=re.M)).strip() if m else ""
        out.append({"file": f.relative_to(ROOT).as_posix(), "summary": first.rstrip(".") + "." if first else ""})
    return out


def capability_details(reg: dict) -> list[dict]:
    out = []
    for c in reg["capabilities"]:
        skill = c.get("skill", "titan-core")
        refs = c.get("references", [])
        out.append({**{k: c.get(k) for k in ("id", "name", "purpose", "status", "platforms", "activate_when", "skip_when",
                                             "categories", "depends_on", "optional", "outputs", "verification", "resources",
                                             "limitations", "load_from_profile")},
                    "skill": skill, "reference_count": len(refs), "scripts": script_summaries(skill)})
    return out


def bot_kit() -> dict:
    tree, names, _ = package.build("bot-kit", cl.SKILLS_DIR, None, False)
    index = json.loads(tree["INDEX.json"])
    mods = []
    for m in index["modules"]:
        text = tree[f"modules/{m['id']}.md"].decode("utf-8")
        mods.append({**m, "text": text, "words": len(text.split())})
    return {"modules": mods, "handoff": tree["handoff-template.md"].decode("utf-8"), "readme": tree["README.md"].decode("utf-8")}


def release_info() -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "release"
        manifest = release.build(out)
        problems, _notes = release.verify(out)
    if problems:
        raise SiteError("release build did not verify: " + "; ".join(problems))
    return manifest


def install_commands() -> dict:
    """Fenced bash blocks of each installation guide, verbatim (the guides are the canonical text)."""
    out = {}
    for f in sorted((ROOT / "docs" / "installation").glob("*.md")):
        blocks, cur, capture = [], None, False
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("```"):
                if cur is not None:
                    if capture:
                        blocks.append("\n".join(cur))
                    cur = None
                else:
                    cur, capture = [], line.strip()[3:].strip() in ("bash", "sh", "shell")
                continue
            if cur is not None:
                cur.append(line)
        out[f.stem] = blocks
    return out


def count_tests() -> dict:
    """Test methods DEFINED in tests/ (a static count of source, not a run result)."""
    n = 0
    files = sorted((ROOT / "tests").glob("test_*.py"))
    for f in files:
        n += len(re.findall(r"^\s+def test_\w+\(", f.read_text(encoding="utf-8"), re.M))
    return {"defined": n, "files": len(files)}


def collect() -> dict:
    wd_text = website_data.render()
    if (ROOT / "docs" / "website-data.json").read_text(encoding="utf-8") != wd_text:
        raise SiteError("docs/website-data.json is stale: run python3 tools/website_data.py --write")
    wd = json.loads(wd_text)
    reg = tr.load(cl.SKILLS_DIR / tr.HOME_SKILL / "registry.json")
    src = release.source_state()
    catalog = _load("benchmarks/suites/catalog.json")["benchmarks"]
    register = _load("docs/improvement-register.json")["entries"]
    claims = _load("docs/claims-registry.json")["claims"]
    compat = _load("distribution/compat.json")
    return {
        "wd": wd, "config": load_config(), "source": src, "registry": reg,
        "capabilities": capability_details(reg), "routes": route_grid(reg), "context": context_lab(reg),
        "patterns": pattern_data(), "contrast": contrast_parity(), "bot": bot_kit(), "release": release_info(),
        "install": install_commands(), "tests": count_tests(), "guide": _load("distribution/guide.json"),
        "catalog": catalog, "register": register, "claims": claims, "compat": compat,
        "walkthrough": walkthrough(reg), "sessions": cli_sessions(), "examples": example_requests(),
        "refinement": router.REFINEMENT_PASSES, "planning": router.PLANNING,
        "categories": list(reg["categories"]),
    }


def source_label(src: dict) -> str:
    """'<revision> (<state>)' from release.source_state(), whose state is clean, uncommitted-changes or unknown."""
    words = {"clean": "clean", "uncommitted-changes": "uncommitted changes"}
    return f"{str(src.get('revision') or 'unknown')[:12]} ({words.get(src.get('state'), 'state unknown')})"


# ---------------------------------------------------------------- build

def build(out: Path) -> dict:
    data = collect()
    if out.exists():
        if not (out / ".groktitan-site").is_file() and any(out.iterdir()):
            raise SiteError(f"{out} exists, is not empty and was not made by this tool; choose another --out")
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / ".groktitan-site").write_text("generated by tools/titan_site.py; safe to delete\n", encoding="utf-8")
    files = pages.render_all(data)
    for rel, content in sorted(files.items()):
        p = out / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            p.write_bytes(content)
        else:
            p.write_text(content, encoding="utf-8")
    for f in sorted(SRC.rglob("*")):
        if f.is_file():
            dest = out / "assets" / f.relative_to(SRC)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, dest)
    return {"pages": sorted(r for r in files if r.endswith(".html")), "files": len(list(out.rglob("*"))),
            "bytes": sum(p.stat().st_size for p in out.rglob("*") if p.is_file()), "source": data["source"]}


# ---------------------------------------------------------------- check

class _Scan(HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr", "path",
            "rect", "circle", "line", "polyline", "polygon", "stop", "use", "ellipse"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []
        self.ids: list[str] = []
        self.stack: list[str] = []
        self.problems: list[str] = []
        self.h1 = 0
        self.title = ""
        self._in_title = False
        self.description = False
        self.main = 0
        self.lang = False
        self.scripts: list[str] = []
        self.buttons: list[dict] = []
        self._button: dict | None = None
        self.headings: list[int] = []
        self.label_depth = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html" and a.get("lang"):
            self.lang = True
        if "id" in a:
            self.ids.append(a["id"])
        for k in ("href", "src"):
            if a.get(k) is not None:
                self.links.append(a[k])
        if tag == "script":
            self.scripts.append(a.get("src") or a.get("type") or "inline")
        if tag == "h1":
            self.h1 += 1
        if re.fullmatch(r"h[1-6]", tag):
            self.headings.append(int(tag[1]))
        if tag == "main":
            self.main += 1
        if tag == "title":
            self._in_title = True
        if tag == "meta" and a.get("name") == "description" and a.get("content"):
            self.description = True
        if tag == "img" and "alt" not in a:
            self.problems.append(f"img without alt: {a.get('src')}")
        if tag == "button":
            self._button = {"label": a.get("aria-label", ""), "text": ""}
        if tag == "label":
            self.label_depth += 1
        if tag in ("input", "select", "textarea") and a.get("type") != "hidden":
            if not (a.get("id") or a.get("aria-label") or a.get("aria-labelledby") or self.label_depth):
                self.problems.append(f"{tag} without id or accessible name")
        if any(k.startswith("on") for k in a):
            self.problems.append(f"inline event handler on <{tag}>")
        if tag not in self.VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag == "label":
            self.label_depth -= 1
        if tag == "title":
            self._in_title = False
        if tag == "button" and self._button is not None:
            if not (self._button["label"].strip() or self._button["text"].strip()):
                self.problems.append("button without an accessible name")
            self._button = None
        if tag in self.VOID:
            return
        if tag in self.stack:
            while self.stack and self.stack[-1] != tag:
                self.problems.append(f"unclosed <{self.stack.pop()}> before </{tag}>")
            self.stack.pop()
        else:
            self.problems.append(f"stray </{tag}>")

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._button is not None:
            self._button["text"] += data


def check_site(out: Path) -> list[str]:
    problems: list[str] = []
    htmls = sorted(out.rglob("*.html"))
    all_files = {p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()}
    repo = website_data.build()["project"]["repository"]
    base = load_config().get("base_url", "").rstrip("/")
    for page in htmls:
        rel = page.relative_to(out).as_posix()
        text = page.read_text(encoding="utf-8")
        scan = _Scan()
        scan.feed(text)
        scan.close()
        problems += [f"{rel}: {p}" for p in scan.problems]
        if scan.stack:
            problems.append(f"{rel}: unclosed tags at end: {scan.stack[-3:]}")
        if not scan.lang:
            problems.append(f"{rel}: <html> has no lang")
        if scan.h1 != 1:
            problems.append(f"{rel}: expected one h1, found {scan.h1}")
        if scan.main != 1:
            problems.append(f"{rel}: expected one <main>, found {scan.main}")
        if not scan.title.strip() or not scan.description:
            problems.append(f"{rel}: missing title or meta description")
        for a, b in zip(scan.headings, scan.headings[1:]):
            if b > a + 1:
                problems.append(f"{rel}: heading level jumps from h{a} to h{b}")
                break
        dup = sorted({i for i in scan.ids if scan.ids.count(i) > 1})
        if dup:
            problems.append(f"{rel}: duplicate ids {dup[:5]}")
        for s in scan.scripts:
            if s.startswith(("http:", "https:", "//")):
                problems.append(f"{rel}: external script {s}")
        for link in scan.links:
            if link.startswith(("mailto:",)):
                problems.append(f"{rel}: mailto link")
                continue
            if link.startswith(("http://", "//")):
                problems.append(f"{rel}: insecure or protocol-relative link {link}")
                continue
            if link.startswith("https://"):
                if not link.startswith(repo) and not (base and link.startswith(base + "/")):
                    problems.append(f"{rel}: external link outside the repository: {link}")
                continue
            if link.startswith(("javascript:", "data:")):
                problems.append(f"{rel}: unsafe link {link[:30]}")
                continue
            path, _, frag = link.partition("#")
            if not path:
                target_ids = scan.ids
            else:
                target = (page.parent / path).resolve()
                try:
                    trel = target.relative_to(out.resolve()).as_posix()
                except ValueError:
                    problems.append(f"{rel}: link escapes the site: {link}")
                    continue
                if trel not in all_files:
                    problems.append(f"{rel}: broken link {link}")
                    continue
                target_ids = None
                if frag and trel.endswith(".html"):
                    t = _Scan()
                    t.feed((out / trel).read_text(encoding="utf-8"))
                    target_ids = t.ids
            if frag and target_ids is not None and frag not in target_ids:
                problems.append(f"{rel}: missing anchor #{frag} in {path or rel}")
    for p in out.rglob("*"):
        if p.is_file() and p.suffix in (".html", ".js", ".css", ".json", ".svg", ".xml", ".txt"):
            text = p.read_text(encoding="utf-8")
            for pat in PRIVATE_PATTERNS:
                m = pat.search(text)
                if m:
                    problems.append(f"{p.relative_to(out).as_posix()}: private-looking text ({pat.pattern})")
            if p.suffix in (".js", ".html") and re.search(r"\b(fetch|XMLHttpRequest|sendBeacon|WebSocket|EventSource|importScripts)\s*\(", text):
                problems.append(f"{p.relative_to(out).as_posix()}: network API call")
            if p.suffix in (".css", ".html") and re.search(r"@import\s+url|fonts\.googleapis|url\(\s*['\"]?https?:", text):
                problems.append(f"{p.relative_to(out).as_posix()}: remote asset in CSS")
            if p.suffix == ".js" and re.search(r"\beval\s*\(|new Function\s*\(|\.innerHTML\s*=|document\.write", text):
                problems.append(f"{p.relative_to(out).as_posix()}: unsafe DOM or eval API")
    return problems


def check(as_json: bool) -> int:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "site"
        try:
            info = build(out)
        except (SiteError, cl.ConnectError, tr.RegistryError, cp.SpecError, router.TaskError, OSError, ValueError) as exc:
            print(f"error: cannot build the site: {exc}", file=sys.stderr)
            return 1
        problems = check_site(out)
        digest = hashlib.sha256()
        for p in sorted(out.rglob("*")):
            if p.is_file():
                digest.update(p.relative_to(out).as_posix().encode() + hashlib.sha256(p.read_bytes()).digest())
    report = {"pages": len(info["pages"]), "files": info["files"], "bytes": info["bytes"], "problems": problems,
              "source": info["source"], "site_digest": digest.hexdigest()}
    if as_json:
        print(json.dumps(report, indent=2))
    else:
        print(f"site: {report['pages']} pages, {report['files']} files, {report['bytes']:,} bytes; "
              f"source {source_label(info['source'])}")
        for p in problems:
            print(f"  problem: {p}")
        print("site check passed" if not problems else f"site check FAILED ({len(problems)} problems)")
    return 0 if not problems else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--out", default=str(DEFAULT_OUT))
    c = sub.add_parser("check")
    c.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        return check(a.json)
    try:
        info = build(Path(a.out))
    except (SiteError, cl.ConnectError, tr.RegistryError, cp.SpecError, router.TaskError, OSError, ValueError) as exc:
        print(f"error: cannot build the site: {exc}", file=sys.stderr)
        return 1
    src = info["source"]
    print(f"built {len(info['pages'])} pages ({info['files']} files, {info['bytes']:,} bytes) into {a.out}")
    print(f"source {source_label(src)}; "
          "preview: open index.html, or serve the folder yourself (see website/README.md)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
