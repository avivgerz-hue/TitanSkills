"""HTML pages for the TitanSkills website (used by tools/titan_site.py; standard library only).

All text that comes from data is escaped here. Interactive parts are progressive: every page is complete
without JavaScript (all panels visible), and website/src/app.js turns them into tabs, filters and selectors.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

import site_md

ROOT = Path(__file__).resolve().parent.parent
CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; "
       "connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'")
NAV = [("usage", "How to use", "usage.html"), ("capabilities", "Capabilities", "capabilities.html"), ("playground", "Playground", "playground.html"),
       ("context", "Context lab", "context.html"), ("install", "Install", "install.html"),
       ("docs", "Docs", "docs/index.html"),
       ("releases", "Releases", "releases.html")]
CAP_SHORT = {"core": "Core", "design": "Design", "engineering": "Engineering", "verify": "Verify", "research": "Research",
             "product": "Product", "flux": "Flux", "memory": "Memory", "workflow": "Workflow"}
STATUS_MARK = {"SUPPORTED": ("●", "supported"), "DOCUMENTED": ("◆", "documented"), "UNVERIFIED": ("○", "unverified"),
               "REJECTED": ("✕", "rejected")}
COMPAT_CLASS = {"LIVE_VERIFIED": "supported", "DOCUMENTED": "documented", "STATIC": "static", "PARTIAL": "partial",
                "UNSUPPORTED": "rejected", "UNKNOWN": "unverified"}

DOC_GROUPS = [
    ("Get started", [("getting-started", "docs/getting-started.md"), ("faq", "docs/faq.md"), ("examples", "docs/examples.md"),
                     ("configuration", "docs/configuration.md")]),
    ("Installation", [("install-terminal", "docs/installation/grok-build-terminal.md"),
                      ("install-agents-window", "docs/installation/grok-build-agents-window.md"),
                      ("install-cloud", "docs/installation/grok-build-cloud.md"),
                      ("install-bot", "docs/installation/grok-bot.md"), ("install-other", "docs/installation/other-agents.md"), ("install-manual", "docs/installation/manual.md"),
                      ("troubleshooting", "docs/installation/troubleshooting.md"), ("titan-connect", "docs/titan-connect.md")]),
    ("Core concepts", [("architecture", "docs/architecture.md"), ("execution-profiles", "docs/execution-profiles.md"),
                       ("context-policy", "docs/context-policy.md"), ("quality-governor", "docs/quality-governor.md"),
                       ("capability-registry", "docs/capability-registry.md"),
                       ("capability-coordination", "docs/capability-coordination.md"), ("components", "docs/components.md")]),
    ("Intelligence skills", [("titan-core", "docs/titan-core.md"), ("titan-design", "docs/titan-design.md"),
                             ("titan-engineering", "docs/titan-engineering.md"), ("titan-verify", "docs/titan-verify.md"),
                             ("titan-research", "docs/titan-research.md"), ("titan-product", "docs/titan-product.md"),
                             ("titan-flux", "docs/titan-flux.md"), ("titan-memory", "docs/titan-memory.md"),
                             ("titan-workflow", "docs/titan-workflow.md"),
                             ("advanced-intelligence", "docs/advanced-intelligence.md")]),
    ("Security", [("security-policy", "SECURITY.md"), ("security-architecture", "docs/security-architecture.md"),
                  ("provenance", "docs/provenance.md")]),
    ("Contributing", [("contributing", "CONTRIBUTING.md"), ("skill-authoring", "docs/skill-authoring.md"),
                      ("architecture-decisions", "docs/architecture-decisions.md")]),
    ("Releases", [("changelog", "CHANGELOG.md"), ("release-notes", "docs/release-notes-0.12.1-preview.1.md"),
                  ("release-process", "docs/release-process.md"), ("roadmap", "ROADMAP.md")]),
    ("Website", [("brand-guidelines", "docs/brand-guidelines.md")]),
]


def e(x) -> str:
    return html.escape(str(x), quote=True)


def fmt(n) -> str:
    return "unknown" if n is None else f"{n:,}"


def json_block(id_: str, data) -> str:
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script type="application/json" id="{e(id_)}">{text}</script>'


def mark_svg(cls: str = "mark", title: str | None = None) -> str:
    t = f"<title>{e(title)}</title>" if title else ""
    hidden = "" if title else ' aria-hidden="true"'
    role = ' role="img"' if title else ""
    return (f'<svg class="{cls}" viewBox="0 0 32 32" width="32" height="32"{hidden}{role} focusable="false">{t}'
            '<rect x="4" y="4" width="24" height="6" rx="1" fill="currentColor"/>'
            '<rect x="12" y="12" width="8" height="5" rx="1" fill="currentColor"/>'
            '<rect x="12" y="19" width="8" height="5" rx="1" fill="currentColor"/>'
            '<rect x="12" y="26" width="8" height="3" rx="1" class="mark-signal"/></svg>')


def cmd(text: str, lang: str = "bash", label: str | None = None) -> str:
    lab = e(label or lang)
    return (f'<div class="cmd"><div class="cmd-bar"><span class="cmd-lang">{lab}</span>'
            f'<button type="button" class="copy" data-copy>Copy</button></div>'
            f'<pre tabindex="0"><code>{e(text)}</code></pre></div>')


def section_head(index: str, title: str, id_: str, lede: str = "") -> str:
    lede_html = f'<p class="lede">{lede}</p>' if lede else ""
    return (f'<header class="section-head"><p class="index-label"><span>{e(index)}</span></p>'
            f'<h2 id="{e(id_)}">{title}</h2>{lede_html}</header>')


def status_badge(status: str) -> str:
    sym, cls = STATUS_MARK.get(status, ("·", "unverified"))
    return f'<span class="status status-{cls}"><span aria-hidden="true">{sym}</span> {e(status.title())}</span>'


def repo_link(d: dict, path: str, label: str | None = None) -> str:
    return f'<a href="{e(d["wd"]["project"]["repository"])}/blob/main/{e(path)}" rel="noopener">{e(label or path)}</a>'


def bar_svg(values: list[tuple[str, int | None, str]], target: int | None, scale: int, label: str) -> str:
    """Horizontal bars on a shared linear scale starting at zero; a dashed line marks the advisory target."""
    rows = len(values)
    h = rows * 22 + 6
    parts = [f'<svg class="bars" viewBox="0 0 600 {h}" preserveAspectRatio="none" role="img" aria-label="{e(label)}">']
    for i, (name, v, cls) in enumerate(values):
        y = 4 + i * 22
        w = 0 if v is None else max(1.0, 600 * v / scale)
        parts.append(f'<rect class="track" x="0" y="{y}" width="600" height="14"/>')
        if v is not None:
            parts.append(f'<rect class="fill {cls}" x="0" y="{y}" width="{w:.1f}" height="14"/>')
    if target:
        x = 600 * target / scale
        parts.append(f'<line class="target" x1="{x:.1f}" y1="0" x2="{x:.1f}" y2="{h}"/>')
    parts.append("</svg>")
    return "".join(parts)


# ---------------------------------------------------------------- layout

NOT_TABBABLE = ' tabindex="-1"'
ARIA_CURRENT = ' aria-current="page"'


def verdict_cell(r: dict) -> str:
    """Context-lab verdict: over by N, within, or no target set (Python 3.11 f-strings cannot hold these quotes)."""
    if not r["target"]:
        return "no target set"
    if r["initial"] > r["target"]:
        return f'<span class="verdict over">over by {fmt(r["initial"] - r["target"])}</span>'
    return '<span class="verdict">within</span>'


def layout(d: dict, path: str, title: str, description: str, body: str, active: str = "",
           scripts: tuple[str, ...] = (), data_blocks: str = "") -> str:
    rel = "../" * path.count("/")
    p = d["wd"]["project"]
    base = d["config"].get("base_url", "").rstrip("/")
    canon = f'<link rel="canonical" href="{e(base)}/{e(path)}">' if base else ""
    og_img = f"{base}/assets/brand/social-preview.png" if base else f"{rel}assets/brand/social-preview.png"
    og_url = f'<meta property="og:url" content="{e(base)}/{e(path)}">' if base else ""
    current = ' aria-current="page"'
    nav = "".join(f'<li><a href="{rel}{href}"{current if key == active else ""}>{e(name)}</a></li>'
                  for key, name, href in NAV)
    src = d["source"]
    rev = src.get("revision") or "unknown"
    state = "clean source" if src.get("state") == "clean" else "uncommitted changes"
    js = "".join(f'<script src="{rel}assets/{s}" defer></script>' for s in (*scripts, "app.js"))
    full_title = f"{title} · TitanSkills" if title != "TitanSkills" else "TitanSkills: Same model. Greater power."
    return f"""<!doctype html>
<html lang="en" class="no-js">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{e(CSP)}">
<meta name="referrer" content="no-referrer">
<title>{e(full_title)}</title>
<meta name="description" content="{e(description)}">
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#0E0F0C">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(full_title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:image" content="{e(og_img)}">
<meta property="og:image:alt" content="TitanSkills: Same model. Greater power. An independent open-source skill framework, technical preview.">
<meta name="twitter:card" content="summary_large_image">
{og_url}{canon}
<link rel="icon" href="{rel}assets/brand/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{rel}assets/styles.css">
{js}
</head>
<body data-page="{e(active or path)}">
<a class="skip" href="#main">Skip to content</a>
<header class="masthead">
  <div class="wrap masthead-bar">
    <a class="brand" href="{rel}index.html" aria-label="TitanSkills home">{mark_svg()}<span class="brand-name">TitanSkills</span></a>
    <a class="build-tag" href="{rel}releases.html"><span class="build-version">{e(p['version'])}</span> <span class="build-maturity">technical preview</span></a>
    <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav">Menu</button>
    <nav id="site-nav" class="site-nav" aria-label="Primary"><ul>{nav}</ul></nav>
  </div>
</header>
<main id="main" tabindex="-1">
{body}
</main>
<footer class="colophon">
  <div class="wrap colophon-grid">
    <div class="colophon-brand">
      <p class="brand brand-static">{mark_svg()}<span class="brand-name">TitanSkills</span></p>
      <p class="colophon-line">Same model. Greater power. A brand line, not a measurement.</p>
      <p class="independence">{e(p['independence'])} Grok is a trademark of its owner and is named here only to describe compatibility.</p>
    </div>
    <nav aria-label="Explore" class="colophon-col"><h2>Explore</h2><ul>
      <li><a href="{rel}capabilities.html">Capabilities</a></li><li><a href="{rel}playground.html">Playground</a></li>
      <li><a href="{rel}context.html">Context lab</a></li><li><a href="{rel}docs/index.html">Documentation</a></li></ul></nav>
    <nav aria-label="Trust" class="colophon-col"><h2>Trust</h2><ul>
      <li><a href="{rel}security.html">Security</a></li><li><a href="{rel}releases.html">Releases</a></li>
      <li><a href="{rel}usage.html">How to use</a></li></ul></nav>
    <nav aria-label="Project" class="colophon-col"><h2>Project</h2><ul>
      <li><a href="{rel}install.html">Install</a></li><li><a href="{rel}contribute.html">Contribute</a></li>
      <li><a href="{e(p['repository'])}" rel="noopener">Source on GitHub</a></li>
      <li><a href="{rel}docs/changelog.html">Changelog</a></li></ul></nav>
  </div>
  <div class="wrap colophon-meta">
    <p>{e(p['license'])} licence. Built by <code>tools/titan_site.py</code> from <code>{e(rev[:12])}</code> ({e(state)}). No analytics, cookies or third-party requests.</p>
  </div>
</footer>
{data_blocks}
</body>
</html>
"""


# ---------------------------------------------------------------- home

HERO_ROUTES = ("eco-small-correction", "balanced-feature", "balanced-research", "apex-premium-website")


def inline_md(text: str) -> str:
    """Escape text, then turn `code` spans into <code> (the only inline markup the example tables use)."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", e(text))


def over_target_sentence(routes: list[dict]) -> str:
    """Say how many routes exceed their advisory target, computed from the plan (never a fixed number)."""
    over = [r for r in routes if r["target"] and r["initial"] > r["target"]]
    words = {0: "No route is", 1: "One route is", 2: "Two routes are", 3: "Three routes are", 4: "Four routes are"}
    lead = words.get(len(over), f"{len(over)} routes are")
    if not over:
        return f"{lead} over its advisory target."
    names = ", ".join(re.sub(r"^[A-Z]+ ", "", r["label"]).lower() for r in over)
    return (f"{lead} over {'its' if len(over) == 1 else 'their'} advisory target ({e(names)}). "
            "Deferring files to later phases keeps the first load smaller.")


CHECK_NAMES = {"diff_review": "Review the diff", "targeted_tests": "Run targeted tests", "acceptance_review": "Check acceptance criteria",
               "build_or_typecheck": "Build or type-check", "regression_tests": "Run regression tests",
               "reproduce_failure": "Reproduce the failure first", "security_review": "Security review",
               "visual_render": "Render and inspect the UI", "accessibility_basics": "Accessibility basics"}
STRATEGY_WORDS = {"direct": "act directly", "debug": "reproduce, isolate, then fix", "staged": "work in staged phases"}


def anatomy(d: dict) -> str:
    """The 'anatomy of a request' stepper: four sample tasks, each routed by tools/route.py at build time."""
    tabs, panels = [], []
    for i, w in enumerate(d["walkthrough"]):
        sel = "true" if i == 0 else "false"
        tabs.append(f'<button type="button" role="tab" id="wt-tab-{e(w["id"])}" aria-controls="wt-{e(w["id"])}" aria-selected="{sel}" '
                    f'class="wt-tab"><span class="route-profile p-{e(w["profile"])}">{e(w["profile"].upper())}</span> {e(w["title"])}</button>')
        meta = "".join(f'<li><span class="k">{e(k.replace("_", " "))}</span> <span class="v">{e(v)}</span></li>' for k, v in w["task"].items())
        skills = [CAP_SHORT[c] for c in w["primary"]] + [CAP_SHORT[c] for c in w["supporting"]]
        loaded = "".join(f"<li><code>{e(f)}</code></li>" for f in w["load"]) or "<li>Core entry point only</li>"
        checks = "".join(f'<li class="lvl-{e(lvl)}"><span class="chk-name">{e(CHECK_NAMES.get(cid, cid.replace("_", " ")))}</span>'
                         f'<span class="chk-lvl">{e(lvl)}</span></li>' for cid, lvl, _avail in w["checks"])
        why = "; ".join(w["rationale"])
        phases = ""
        if len(w["phases"]) > 1:
            phases = '<p class="wt-note">Phases: ' + " → ".join(e(p[0]) for p in w["phases"]) + "</p>"
        steps = [
            ("You ask", f'<p class="wt-prompt"><q>{e(w["prompt"])}</q></p><p class="wt-note">A sample request from the docs.</p>'),
            ("Task metadata", f'<ul class="wt-meta">{meta}</ul><p class="wt-note">Set by the host or by you. Core never parses free text for routing.</p>'),
            ("Profile", f'<p class="wt-big p-{e(w["profile"])}">{e(w["profile"].upper())}</p><p class="wt-note">{e(why)}. Planning: {e(w["planning"])}.</p>'),
            ("Skills loaded", f'<p class="wt-skills">{e(" + ".join(skills))}</p><ul class="wt-files">{loaded}</ul>'
                              f'<p class="wt-note"><span class="num-em" data-count="{w["initial"]}">{fmt(w["initial"])}</span> est. tokens first; '
                              f'{len(w["on_demand"])} more files only on demand.</p>{phases}'),
            ("Checks", f'<ul class="wt-checks">{checks}</ul><p class="wt-note">Strategy: {e(STRATEGY_WORDS.get(w["strategy"][0], w["strategy"][0]))}. '
                       f'Refinement passes: {w["refinement"]}.</p>'),
            ("Report", f'<p class="wt-big wt-status">{e(w["ceiling"])}</p><p class="wt-note">The best status this route can report, and only '
                       'if every required check ran and passed. Otherwise the report says partial, blocked or failed.</p>'),
        ]
        lis = "".join(f'<li class="wt-step"><span class="wt-idx" aria-hidden="true">{n:02d}</span><h3 class="wt-h">{e(t)}</h3>{body}</li>'
                      for n, (t, body) in enumerate(steps, 1))
        panels.append(f'<div role="tabpanel" id="wt-{e(w["id"])}" aria-labelledby="wt-tab-{e(w["id"])}" class="wt-panel" tabindex="0">'
                      f'<ol class="wt-steps">{lis}</ol></div>')
    return (f'<div class="walkthrough" data-tabs data-nohash data-anatomy><div class="wt-tabs" role="tablist" aria-label="Sample task">{"".join(tabs)}</div>'
            f'{"".join(panels)}<div class="wt-foot"><button type="button" class="button button-small" data-wt-replay hidden>Replay</button>'
            '<p class="fineprint">Every value above is the output of <code>tools/route.py</code> and <code>tools/context_plan.py</code>, '
            'run when this site was built.</p></div></div>')


def terminal(d: dict, ids: tuple[str, ...] = ("plan", "install", "uninstall"), label: str = "Installer session") -> str:
    """Real installer and doctor output captured at build time in a temporary folder, replayed as a terminal."""
    sessions = [s for s in d["sessions"] if s["id"] in ids]
    chips = "".join(f'<li data-term-chip="{n}"><span class="num">{n + 1}</span> {e(s["title"])}</li>' for n, s in enumerate(sessions))
    blocks = []
    for n, s in enumerate(sessions):
        lines = "".join(f'<span class="ln">{e(line) if line else " "}</span>' for line in s["output"].splitlines())
        blocks.append(f'<div class="term-block" data-term-step="{n}"><p class="term-cmd"><span class="term-prompt" aria-hidden="true">$</span> '
                      f'<code class="term-typed">{e(s["command"])}</code></p><pre class="term-out">{lines}</pre></div>')
    return (f'<figure class="terminal" data-terminal><div class="term-bar"><span class="term-dots" aria-hidden="true"><i></i><i></i><i></i></span>'
            f'<span class="term-title">TitanSkills checkout · bash</span><button type="button" class="term-replay" data-term-replay hidden>Replay</button></div>'
            f'<ol class="term-chips" aria-hidden="true">{chips}</ol>'
            f'<div class="term-screen" tabindex="0" role="region" aria-label="{e(label)}">{"".join(blocks)}</div>'
            '<figcaption>Real output of <code>tools/install.py</code>, captured when this site was built, '
            'in a temporary folder shown here as <code>~/my-project</code>. Your output will name your own folder.</figcaption></figure>')


def hero_dial(d: dict) -> str:
    import math
    caps = [c for c in d["capabilities"] if c["id"] != "core"]
    cx = cy = 240
    parts = ['<svg class="dial" viewBox="0 0 480 480" role="img" aria-labelledby="dial-title dial-desc">',
             '<title id="dial-title">Titan Core and eight specialist capabilities</title>',
             '<desc id="dial-desc">A ring of eight specialists around Titan Core. Highlighted specialists are the ones the '
             'selected example route asks the host to use; the others stay unloaded.</desc>',
             '<defs><linearGradient id="sweep-grad" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ff7a3d" stop-opacity="0"/>'
             '<stop offset="1" stop-color="#ff7a3d" stop-opacity="0.22"/></linearGradient>'
             '<radialGradient id="core-glow"><stop offset="0" stop-color="#ff7a3d" stop-opacity="0.35"/>'
             '<stop offset="1" stop-color="#ff7a3d" stop-opacity="0"/></radialGradient></defs>',
             f'<circle class="core-halo" cx="{cx}" cy="{cy}" r="110" fill="url(#core-glow)"/>',
             '<g class="dial-ticks">']
    for i in range(120):
        a = i * 3 * math.pi / 180
        r1, r2 = (222, 236) if i % 10 == 0 else (228, 234)
        parts.append(f'<line class="tick{" tick-major" if i % 10 == 0 else ""}" x1="{cx + r1 * math.sin(a):.1f}" y1="{cy - r1 * math.cos(a):.1f}" '
                     f'x2="{cx + r2 * math.sin(a):.1f}" y2="{cy - r2 * math.cos(a):.1f}"/>')
    parts.append("</g>")
    # radar sweep: a 40-degree wedge that turns slowly (decorative)
    a0, a1 = 0.0, 40 * math.pi / 180
    parts.append(f'<g class="dial-sweep"><path d="M{cx} {cy} L{cx + 218 * math.sin(a0):.1f} {cy - 218 * math.cos(a0):.1f} '
                 f'A218 218 0 0 1 {cx + 218 * math.sin(a1):.1f} {cy - 218 * math.cos(a1):.1f} Z" fill="url(#sweep-grad)"/></g>')
    parts.append(f'<circle class="ring" cx="{cx}" cy="{cy}" r="160"/><circle class="ring ring-inner" cx="{cx}" cy="{cy}" r="96"/>')
    parts.append(f'<g class="dial-orbit"><circle class="orbit-dot" cx="{cx}" cy="{cy - 96}" r="3"/></g>')
    for i, c in enumerate(caps):
        a = (i * 45 + 22.5) * math.pi / 180
        x, y = cx + 160 * math.sin(a), cy - 160 * math.cos(a)
        coords = (f'x1="{cx + 58 * math.sin(a):.1f}" y1="{cy - 58 * math.cos(a):.1f}" '
                  f'x2="{x - 21 * math.sin(a):.1f}" y2="{y + 21 * math.cos(a):.1f}"')
        parts.append(f'<line class="spoke" data-cap="{e(c["id"])}" {coords}/>')
        parts.append(f'<line class="spoke pulse" data-cap="{e(c["id"])}" {coords} pathLength="100"/>')
    for i, c in enumerate(caps):
        a = (i * 45 + 22.5) * math.pi / 180
        x, y = cx + 160 * math.sin(a), cy - 160 * math.cos(a)
        parts.append(f'<g class="node" data-cap="{e(c["id"])}"><circle class="node-ring" cx="{x:.1f}" cy="{y:.1f}" r="27"/><circle cx="{x:.1f}" cy="{y:.1f}" r="21"/>'
                     f'<text class="node-num" x="{x:.1f}" y="{y + 4:.1f}" text-anchor="middle">{i + 2:02d}</text>'
                     f'<text class="node-label" x="{x:.1f}" y="{y + 37:.1f}" text-anchor="middle">{e(CAP_SHORT[c["id"]].upper())}</text></g>')
    parts.append(f'<g class="node node-core on" data-cap="core"><circle cx="{cx}" cy="{cy}" r="56"/>'
                 f'<text x="{cx}" y="{cy - 4}" text-anchor="middle" class="core-label">TITAN</text>'
                 f'<text x="{cx}" y="{cy + 14}" text-anchor="middle" class="core-sub">CORE</text></g>')
    parts.append("</svg>")
    return "".join(parts)


def install_count(d: dict) -> int | None:
    plan = next((s for s in d["sessions"] if s["id"] == "plan"), None)
    m = re.search(r"Changes:\s+(\d+) create", plan["output"]) if plan else None
    return int(m.group(1)) if m else None


def page_home(d: dict) -> str:
    p, wd = d["wd"]["project"], d["wd"]
    routes = {r["id"]: r for r in d["context"]}
    first = routes[HERO_ROUTES[0]]
    radios = "".join(
        f'<label class="route-option"><input type="radio" name="hero-route" value="{e(rid)}"{" checked" if i == 0 else ""}>'
        f'<span class="route-profile p-{e(routes[rid]["profile"])}">{e(routes[rid]["profile"].upper())}</span>'
        f'<span class="route-label">{e(re.sub(r"^[A-Z]+ ", "", routes[rid]["label"]))}</span></label>'
        for i, rid in enumerate(HERO_ROUTES))
    hero_data = {rid: {k: routes[rid][k] for k in ("profile", "capabilities", "initial", "target", "files_initial",
                                                    "files_expanded", "expanded")} for rid in HERO_ROUTES}
    caps = d["capabilities"]
    cap_rows = "".join(
        f'<li class="reveal"><a class="glow" href="capabilities.html#cap-{e(c["id"])}"><span class="num">{i:02d}</span>'
        f'<span class="cap-name">{e(c["name"])}</span><span class="cap-purpose">{e(c["purpose"].split(". ")[0].rstrip("."))}.</span></a></li>'
        for i, c in enumerate(caps, 1))
    marquee_items = "".join(f'<li><span class="num">{i:02d}</span> {e(c["name"])}</li>' for i, c in enumerate(caps, 1))
    prof = wd["profiles"]
    profile_cols = "".join(
        f'<article class="profile p-{k} glow reveal"><h3><span class="profile-name">{k.upper()}</span></h3>'
        f'<p class="profile-summary">{e(v["summary"])}</p><dl class="spec">'
        f'<dt>Use when</dt><dd>{e(v["use_when"])}</dd><dt>Example</dt><dd>{e(v["example"])}</dd>'
        f'<dt>Planning</dt><dd>{e(d["planning"][k])}</dd><dt>Refinement passes</dt><dd>{d["refinement"][k]}</dd></dl></article>'
        for k, v in prof.items())
    scale = max(r["initial"] for r in d["context"]) * 1.05
    ctx_rows = "".join(
        f'<li class="ctx-row"><span class="ctx-name"><span class="route-profile p-{e(r["profile"])}">{e(r["profile"].upper())}</span> '
        f'{e(re.sub(r"^[A-Z]+ ", "", r["label"]))}</span>'
        f'{bar_svg([("initial", r["initial"], "over" if r["target"] and r["initial"] > r["target"] else "ok")], r["target"], int(scale), "Planned initial context " + fmt(r["initial"]) + " estimated tokens against an advisory target of " + fmt(r["target"]))}'
        f'<span class="ctx-num">{fmt(r["initial"])}<span class="ctx-target"> / {fmt(r["target"]) if r["target"] else "no target"}</span></span></li>'
        for r in d["context"])
    counts = wd["claims"]["counts_by_status"]
    total = sum(counts.values())
    claim_seg = "".join(f'<li class="seg status-{STATUS_MARK[s][1]}"><span class="seg-num" data-count="{n}">{n}</span> {e(s.title())}</li>'
                        for s, n in sorted(counts.items(), key=lambda kv: ["SUPPORTED", "DOCUMENTED", "UNVERIFIED", "REJECTED"].index(kv[0])))
    open_n = wd["improvement_register"]["counts_by_status"].get("open", 0)
    files_n = install_count(d)
    stats = [(len(caps), "Agent Skills", "one router, eight specialists"),
             (files_n, "files in a full install", "previewed before anything is written"),
             (d["tests"]["defined"], "tests defined", "standard-library Python, run locally"),
             (len(d["context"]), "documented routes", "each planned by the context tool"),
             (0, "network modules in its tools", "enforced by a test")]
    stat_html = "".join(f'<li class="stat reveal"><span class="stat-num" data-count="{n}">{fmt(n)}</span>'
                        f'<span class="stat-label">{e(lab)}</span><span class="stat-sub">{e(sub)}</span></li>' for n, lab, sub in stats if n is not None)
    body = f"""
<section class="hero" aria-labelledby="hero-title">
  <div class="hero-bg" aria-hidden="true"><span class="hero-grid-lines"></span><span class="glow-orb orb-1"></span><span class="glow-orb orb-2"></span></div>
  <div class="wrap hero-grid">
    <div class="hero-copy">
      <p class="kicker"><span class="kicker-dot" aria-hidden="true"></span>Open-source Agent Skills for every AI agent</p>
      <h1 id="hero-title" class="hero-title"><span class="line"><span class="w">Same</span> <span class="w">model.</span></span> <span class="line hero-accent"><span class="w">Greater</span> <span class="w">power.</span></span></h1>
      <p class="hero-lede">TitanSkills is an independent framework of nine Agent Skills: a Core router and eight specialists for
      design, engineering, verification, research, product, context, memory and workflow. It gives the agent you already
      use structured methods, deterministic checks and an honest way to report what it verified.</p>
      <div class="actions"><a class="button button-primary shine" href="usage.html">Start in 60 seconds</a>
        <a class="button" href="#anatomy">Watch a request</a><a class="button button-ghost" href="install.html">Install options</a></div>
      <ul class="status-strip" aria-label="Project status">
        <li><span class="dot dot-warn" aria-hidden="true"></span>Technical preview {e(p['version'])}</li>
        <li><span class="dot" aria-hidden="true"></span>Release files unsigned</li>
        <li><span class="dot" aria-hidden="true"></span>MIT licensed</li>
      </ul>
    </div>
    <figure class="instrument" aria-labelledby="instrument-cap">
      <div class="instrument-top"><span class="instrument-name">Route monitor</span>
        <button type="button" class="tour-toggle" data-tour hidden><span class="tour-icon" aria-hidden="true"></span><span class="tour-word">Pause tour</span></button></div>
      {hero_dial(d)}
      <fieldset class="route-picker"><legend>Example task</legend>{radios}</fieldset>
      <div class="readout" aria-live="polite" data-readout>
        <div class="readout-row"><span class="k">Profile</span><span class="v" data-r="profile">{e(first['profile'].upper())}</span></div>
        <div class="readout-row"><span class="k">Capabilities</span><span class="v" data-r="caps">{e(', '.join(CAP_SHORT[c] for c in first['capabilities']))}</span></div>
        <div class="readout-row"><span class="k">Loaded first</span><span class="v"><span data-r="initial">{fmt(first['initial'])}</span> est. tokens · <span data-r="files">{first['files_initial']} file{'s' if first['files_initial'] != 1 else ''}</span></span></div>
        <div class="readout-row"><span class="k">Advisory target</span><span class="v"><span data-r="target">{fmt(first['target']) if first['target'] else 'none set'}</span> <span data-r="verdict" class="verdict{' over' if first['target'] and first['initial'] > first['target'] else ''}">{('over' if first['initial'] > first['target'] else 'within') if first['target'] else 'no target'}</span></span></div>
        <div class="meter" aria-hidden="true"><span class="meter-fill" data-r="meter"></span><span class="meter-target" data-r="meter-target"></span></div>
      </div>
      <figcaption id="instrument-cap">Real routes from <code>benchmarks/context/routes.json</code>, planned by
      <code>tools/context_plan.py</code> at build time. Estimates (characters ÷ 4), not provider tokens or a live trace.</figcaption>
    </figure>
  </div>
</section>

<div class="marquee" aria-hidden="true"><ul class="marquee-track">{marquee_items}{marquee_items}</ul></div>

<section class="band band-stats" aria-label="At a glance">
  <div class="wrap"><ul class="stat-row">{stat_html}</ul>
  <p class="fineprint">Counts are read from the repository when the site is built. Tests are counted in source, not a CI result.</p></div>
</section>

<section class="band band-anatomy" aria-labelledby="anatomy">
  <div class="wrap">
    {section_head('01', 'Watch a request move through TitanSkills', 'anatomy', 'Pick a task. Core turns its metadata into a profile, loads only the skills it needs, and names the checks that must pass before the work can be called verified.')}
    {anatomy(d)}
  </div>
</section>

<section class="band band-start" aria-labelledby="start">
  <div class="wrap split split-start">
    <div class="reveal">{section_head('02', 'From zero to installed in 60 seconds', 'start', 'Preview every file, apply on purpose, check the result, and remove it cleanly whenever you like. This is the real output of the installer.')}
      <ol class="mini-steps">
        <li><span class="num">1</span><span><strong>Preview.</strong> Nothing is written.</span></li>
        <li><span class="num">2</span><span><strong>Apply</strong> with <code>--apply</code>, on purpose.</span></li>
        <li><span class="num">3</span><span><strong>Check</strong> with the read-only doctor.</span></li>
        <li><span class="num">4</span><span><strong>Ask Grok</strong> to list its skills, or invoke <code>/titan-core</code>.</span></li>
      </ol>
      <div class="actions"><a class="button button-primary shine" href="usage.html">Read the how-to guide</a><a class="button" href="install.html">Choose your environment</a></div>
    </div>
    <div class="reveal">{terminal(d)}</div>
  </div>
</section>

<section class="band band-ledger" aria-labelledby="what">
  <div class="wrap">
    {section_head('03', 'What it is, and what it is not', 'what')}
    <div class="ledger">
      <div class="ledger-col reveal"><h3>It is</h3><ul class="ticks">
        <li>Nine Agent Skills in the open <code>SKILL.md</code> format, loaded only when a task needs them.</li>
        <li>Structured routing: a category, complexity and risk choose a profile, capabilities and checks.</li>
        <li>Specialist methods for design, engineering, verification, research and product work.</li>
        <li>Deterministic helpers in standard-library Python: contrast, routing, context plans, record validators.</li>
        <li>A preview-first installer, a read-only doctor and five reproducible package formats.</li>
        <li>An evidence system that keeps what is verified apart from what is not.</li></ul></div>
      <div class="ledger-col ledger-not reveal"><h3>It is not</h3><ul class="crosses">
        <li>A new model, a model upgrade or a change to Grok's reasoning settings.</li>
        <li>A way to unlock products, raise usage limits or bypass any restriction.</li>
        <li>A sandbox for running untrusted code.</li>
        <li>An xAI product, or endorsed by xAI.</li></ul></div>
    </div>
  </div>
</section>

<section class="band" aria-labelledby="caps">
  <div class="wrap split">
    <div class="reveal">{section_head('04', 'Nine capabilities, loaded by need', 'caps', 'Core reads structured task metadata and asks the host to load only the specialists a task calls for. A typo fix needs one skill entry point; a complete application needs several.')}
      <p><a class="more" href="capabilities.html">Open the capability explorer</a></p></div>
    <ol class="cap-index">{cap_rows}</ol>
  </div>
</section>

<section class="band band-profiles" aria-labelledby="profiles">
  <div class="wrap">
    {section_head('05', 'Three execution profiles', 'profiles', e(wd['profiles_note'].split('. ', 1)[1]))}
    <div class="profiles">{profile_cols}</div>
  </div>
</section>

<section class="band" aria-labelledby="context">
  <div class="wrap">
    {section_head('06', 'Context, measured in the open', 'context', f'Planned instructions for {len(d["context"])} documented routes, against advisory targets. ' + over_target_sentence(d["context"]))}
    <ul class="ctx-list reveal" aria-label="Planned initial context per route, estimated tokens">{ctx_rows}</ul>
    <p class="fineprint">Bars share one linear scale from zero. The dashed line is the advisory target. Estimates are characters ÷ 4 of the files a route asks the host to load; they are not provider tokens, usage or cost. <a href="context.html">Open the context lab</a>.</p>
  </div>
</section>

<section class="band band-finale" aria-labelledby="contribute-h">
  <div class="wrap finale reveal">
    <p class="index-label"><span>07</span></p>
    <h2 id="contribute-h" class="finale-title">Give the agent you already use a method.</h2>
    <p class="lede">Install it in a minute, remove it in one command. Then help shape what comes next.</p>
    <div class="actions"><a class="button button-primary shine" href="usage.html">How to use TitanSkills</a><a class="button" href="contribute.html">How to contribute</a><a class="button button-ghost" href="security.html">Security and trust</a></div>
  </div>
</section>
"""
    return layout(d, "index.html", "TitanSkills",
                  "TitanSkills: an independent open-source framework of nine Agent Skills for Grok Build, Grok Bot and any agent that reads Agent Skills. "
                  "Technical preview with deterministic tools, honest evidence and preview-first installation.",
                  body, "", data_blocks=json_block("hero-routes", hero_data))


QUICK_OS = [("unix", "macOS / Linux", "bash", "python3", "~/my-project"),
            ("win", "Windows PowerShell", "powershell", "python", '"$HOME\\my-project"')]


def quickstart(d: dict, repo: str) -> str:
    """The five-step start, once per shell: python3 and ~ on macOS and Linux, python and $HOME on Windows PowerShell."""
    n = install_count(d)
    files = f" ({n} files)" if n else ""
    tabs, panels = [], []
    for i, (key, name, lang, py, proj) in enumerate(QUICK_OS):
        sel = "true" if i == 0 else "false"
        tabs.append(f'<button type="button" role="tab" id="os-tab-{key}" aria-controls="os-{key}" aria-selected="{sel}" class="wt-tab">{e(name)}</button>')
        scope = f"--scope terminal-project --project {proj}"
        steps = [
            ("Get the source", cmd(f"git clone {repo}" + chr(10) + "cd TitanSkills", lang),
             "<strong>Writes:</strong> a new <code>TitanSkills</code> folder where you run it. Run the next two steps from inside it."),
            ("Preview", cmd(f"{py} tools/install.py plan {scope}", lang),
             "<strong>Writes nothing.</strong> Read the destination and the list of files it would create."),
            ("Apply and check", cmd(f"{py} tools/install.py install {scope} --apply" + chr(10) + f"{py} tools/doctor.py check {scope}", lang),
             f"<strong>Writes:</strong> <code>.grok/skills/</code> inside your project{files}. The doctor only reads."),
            ("Open your project and start Grok", cmd(f"cd {proj}" + chr(10) + "grok", lang),
             "Grok Build loads project skills from <code>.grok/skills/</code> in the folder you start it from, so start it inside your project. "
             "<code>grok</code> is Grok Build&rsquo;s terminal command; TitanSkills does not install it."),
            ("Ask Grok", '<p class="say"><q>List your skills.</q></p>',
             "Or invoke <code>/titan-core</code>. Then ask for real work in your own words."),
        ]
        lis = "".join(f'<li><span class="minute-n">{k}</span><h3>{e(t)}</h3>{body}<p>{note}</p></li>' for k, (t, body, note) in enumerate(steps, 1))
        extra = ('<p class="fineprint">If <code>python</code> is not found, try <code>py</code>.</p>') if key == "win" else ""
        panels.append(f'<div role="tabpanel" id="os-{key}" aria-labelledby="os-tab-{key}" class="os-panel" tabindex="0"><ol class="minute">{lis}</ol>{extra}</div>')
    note = ('<div class="notice placeholder-note"><p><strong>Replace the project path.</strong> <code>~/my-project</code> (macOS, Linux) and '
            '<code>"$HOME\\my-project"</code> (Windows) stand for <em>your</em> project: the folder of the code you want Grok to work on, '
            'for example <code>~/code/shop</code> or <code>"C:\\Users\\you\\code\\shop"</code>. Use the same path in every command. '
            'The <code>TitanSkills</code> folder is only where you run the installer from; the skills are copied into your project.</p></div>')
    return (f'{note}<div class="os-tabs" data-tabs data-nohash><div class="wt-tabs" role="tablist" aria-label="Your system">{"".join(tabs)}</div>'
            f'{"".join(panels)}</div>')


# ---------------------------------------------------------------- how to use

USAGE_ENVS = [("terminal", "Grok Build Terminal", "A terminal session in your project.", "terminal-project"),
              ("agents", "Agents Window", "The desktop Agents Window; plain skills or the native plugin.", "agents-project"),
              ("cloud", "Cloud Agents", "Skills committed to the repository the cloud agent clones.", "agents-project"),
              ("bot", "Grok Bot", "A text kit you paste or attach; Bot has no documented skill import.", None)]


def page_usage(d: dict) -> str:
    repo = d["wd"]["project"]["repository"]
    guide = d["guide"]["profiles"]
    sess = {s["id"]: s for s in d["sessions"]}
    toc = [("u-minute", "In one minute"), ("u-before", "Before you start"), ("u-path", "Choose your path"), ("u-install", "Install, step by step"),
           ("u-use", "Use it"), ("u-profiles", "Choose a profile"), ("u-local", "Try it without a model"), ("u-update", "Update and remove"),
           ("u-help", "When something is off")]
    toc_html = "".join(f'<li><a href="#{a}"><span class="num">{i:02d}</span> {e(t)}</a></li>' for i, (a, t) in enumerate(toc, 1))
    paths = "".join(f'<li class="reveal"><a class="path-card glow" href="install.html#env-{k}"><span class="path-name">{e(n)}</span>'
                    f'<span class="path-sub">{e(sub)}</span><span class="path-scope">{e("--scope " + sc) if sc else "text kit, no installer"}</span></a></li>'
                    for k, n, sub, sc in USAGE_ENVS)
    areas = sorted({x["area"] for x in d["examples"]}, key=lambda a: [x["area"] for x in d["examples"]].index(a))
    chips = '<button type="button" class="chip" aria-pressed="true" data-area="all">All</button>' + "".join(
        f'<button type="button" class="chip" aria-pressed="false" data-area="{e(a)}">{e(a)}</button>' for a in areas)
    ex_cards = "".join(
        f'<li class="ex-card glow" data-area="{e(x["area"])}"><p class="ex-area">{e(x["area"])} · <span class="route-profile p-{e(x["profile"].split()[0].lower())}">{e(x["profile"])}</span></p>'
        f'<h3>{e(x["goal"])}</h3><p class="ex-prompt"><q>{inline_md(x["prompt"])}</q></p>'
        f'<dl class="spec"><dt>Intended workflow</dt><dd>{inline_md(x["workflow"])}</dd><dt>How it is checked</dt><dd>{inline_md(x["verify"])}</dd></dl></li>'
        for x in d["examples"])
    prof_cards = "".join(
        f'<article class="profile p-{k} glow reveal"><h3><span class="profile-name">{k.upper()}</span></h3><p class="profile-summary">{e(v["summary"])}</p>'
        f'<dl class="spec"><dt>Use when</dt><dd>{e(v["use_when"])}</dd><dt>Say</dt><dd><q>{e(v["example"])}</q> + <q>use the {k.upper()} profile</q></dd></dl></article>'
        for k, v in guide.items() if not k.startswith("_"))
    demos = [("Route a risky bug fix", """echo '{"category":"bugfix","risk":"high"}' | python3 tools/route.py -""",
              "Which profile and skills a high-risk bug fix selects, and why."),
             ("Plan context for every route", "python3 tools/context_plan.py benchmarks/context/routes.json",
              "Which files each route asks a host to load, as estimated tokens."),
             ("Check a colour pair", 'python3 skills/titan-design/scripts/contrast.py "#767676" "#ffffff"', "A WCAG contrast ratio."),
             ("Find an engineering pattern", "python3 skills/titan-engineering/scripts/patterns.py select --tag retry",
              "A reviewed pattern with a way to verify it."),
             ("Validate a workflow contract", "python3 skills/titan-workflow/scripts/workflow.py validate skills/titan-workflow/data/workflows/csv-cleanup.json",
              "Checks the contract; its steps are never executed.")]
    demo_html = "".join(f'<li class="demo reveal"><h3>{e(t)}</h3><p>{e(why)}</p>{cmd(c)}</li>' for t, c, why in demos)
    body = f"""
<section class="page-intro page-intro-usage"><div class="wrap usage-intro">
  <div><p class="kicker">How to use</p>
  <h1>Install it, ask for work, read the report.</h1>
  <p class="lede">TitanSkills is a set of skills your AI agent reads. You do not run it like an app: you put the skills where your agent
  looks for them (the examples use Grok Build; other agents are covered in the install centre), then ask for work as usual. This page takes you from nothing to a checked install, then shows what to ask for.</p>
</div>
  <nav class="usage-toc" aria-label="On this page"><ol>{toc_html}</ol></nav>
</div></section>

<section class="band" aria-labelledby="u-minute"><div class="wrap">
  {section_head('01', 'In one minute', 'u-minute', 'Five steps. Cloning downloads TitanSkills into a new folder; the preview writes nothing; only <code>--apply</code> writes into your project.')}
  {quickstart(d, repo)}
</div></section>

<section class="band band-tint" aria-labelledby="u-before"><div class="wrap split">
  {section_head('02', 'Before you start', 'u-before')}
  <ul class="ticks reveal">
    <li><strong>To use the skills:</strong> an AI agent that reads Agent Skills folders. Nothing else.</li>
    <li><strong>For the installer and helpers:</strong> Python 3.11 or newer (<code>python3 --version</code>). Standard library only; nothing is downloaded.</li>
    <li><strong>Optional:</strong> Node and a Playwright you already have, for the local layout probes. Skills load without them.</li>
    <li><strong>No API key, account or payment.</strong> TitanSkills never talks to the network.</li>
  </ul>
</div></section>

<section class="band" aria-labelledby="u-path"><div class="wrap">
  {section_head('03', 'Choose your path', 'u-path', 'Install one distribution per skill: a second copy can make a host list each skill twice.')}
  <ul class="paths">{paths}</ul>
  <p class="fineprint">Each card opens the exact commands from that environment's guide. Want only part of it? Add <code>--skills titan-design</code> (or another set) to the install command; the <a href="install.html#builder">command builder</a> shows every option.</p>
</div></section>

<section class="band band-tint" aria-labelledby="u-install"><div class="wrap split split-start">
  <div class="reveal">{section_head('04', 'Install, step by step', 'u-install', 'This is what you will see (captured on Linux). The preview writes nothing; the second command writes into your project; removal is one command.')}
    <ol class="mini-steps">
      <li><span class="num">1</span><span><strong>Preview</strong> lists the destination, version, skills and every file it would create.</span></li>
      <li><span class="num">2</span><span><strong>Apply</strong> writes exactly that. An existing file of yours stops the run instead of being overwritten.</span></li>
      <li><span class="num">3</span><span><strong>Doctor</strong> checks every installed file and names the next step for any problem.</span></li>
      <li><span class="num">4</span><span><strong>Remove</strong> deletes only unchanged files it installed; anything you edited stays and is named.</span></li>
    </ol></div>
  <div class="reveal">{terminal(d, label="Installer session, step by step")}</div>
</div></section>

<section class="band" aria-labelledby="u-use"><div class="wrap">
  {section_head('05', 'Use it', 'u-use', 'Ask for work in your own words. The host decides when a skill applies; you can also name one, or a profile, in the request.')}
  <div class="filter-bar" role="group" aria-label="Filter examples by area">{chips}</div>
  <p class="hint" aria-live="polite" data-ex-count>{len(d['examples'])} example requests</p>
  <ul class="examples">{ex_cards}</ul>
  <p class="fineprint">Prompts and workflows from <a href="docs/examples.html">the examples guide</a>. They describe what the skills ask the agent to do; they are not recorded Grok output.</p>
</div></section>

<section class="band band-profiles" aria-labelledby="u-profiles"><div class="wrap">
  {section_head('06', 'Choose a profile', 'u-profiles', 'Say it in your request. With the native plugin in the Agents Window you can use <code>/titan-eco</code>, <code>/titan-balanced</code>, <code>/titan-apex</code> and <code>/titan-handoff</code> .')}
  <div class="profiles">{prof_cards}</div>
  <p class="fineprint">{e(guide['_note'])}</p>
</div></section>

<section class="band" aria-labelledby="u-local"><div class="wrap">
  {section_head('07', 'Try it without a model', 'u-local', 'These run locally and deterministically, with no model and no network. They show the framework’s tools, not Grok’s behaviour. The <a href="playground.html">playground</a> runs the same logic in your browser.')}
  <ul class="demos">{demo_html}</ul>
  <p class="fineprint">Shown for macOS and Linux. On Windows PowerShell type <code>python</code> instead of <code>python3</code>; the first demo pipes JSON, which works the same in PowerShell.</p>
</div></section>

<section class="band band-tint" aria-labelledby="u-update"><div class="wrap split">
  <div>{section_head('08', 'Update and remove', 'u-update', 'Both preview by default; add <code>--apply</code> to act. Update replaces only files you have not changed. Unrelated files in the same folder are never touched.')}</div>
  <div class="reveal">{cmd('python3 tools/install.py update --scope agents-project --project ~/my-project' + chr(10) + 'python3 tools/install.py uninstall --scope agents-project --project ~/my-project')}
  <p class="fineprint">Windows PowerShell: <code>python</code> instead of <code>python3</code>, and <code>"$HOME\\my-project"</code> for the project.</p></div>
</div></section>

<section class="band" aria-labelledby="u-help"><div class="wrap">
  {section_head('09', 'When something is off', 'u-help')}
  <ul class="help-grid">
    <li class="reveal"><a class="glow" href="docs/troubleshooting.html"><strong>Troubleshooting</strong><span>Conflicts, a skill that does not appear, recovery.</span></a></li>
    <li class="reveal"><a class="glow" href="docs/faq.html"><strong>FAQ</strong><span>What it changes, what it cannot do, and why.</span></a></li>
    <li class="reveal"><a class="glow" href="docs/configuration.html"><strong>Configuration</strong><span>Every scope and where it writes.</span></a></li>
    <li class="reveal"><a class="glow" href="install.html"><strong>Install centre</strong><span>Every environment, the command builder and the Bot kit.</span></a></li>
  </ul>
</div></section>
"""
    return layout(d, "usage.html", "How to use", "How to use TitanSkills: install the skills safely, check the result, ask Grok for work, "
                  "choose a profile and remove it again. With real installer output.", body, "usage")


# ---------------------------------------------------------------- capabilities

ARCH_NODES = [
    ("task", "Your task", "input",
     "Structured metadata the host or you decide: category, complexity, risk, uncertainty, quality bar, budget. Free text is never parsed for routing.",
     "tools/route.py"),
    ("core", "Titan Core", "core",
     "Frames the task, recommends a strategy and an execution profile, selects capabilities and checks, sets stopping conditions and writes the completion report.",
     "skills/titan-core/SKILL.md"),
    ("profile", "Execution profile", "core",
     "ECO, BALANCED or APEX: a behavioural policy for planning depth, references and refinement passes (0, 1 or 2). Not a model setting.",
     "docs/execution-profiles.md"),
    ("specialists", "Specialists", "spec",
     "Design, Engineering, Verify, Research, Product, Flux, Memory and Workflow. Only those the route selects are loaded; their mode tables point to a few references each.",
     "skills/titan-core/registry.json"),
    ("references", "References", "res",
     "Detail lives one level deep in references/. Routes load some up front and offer the rest on demand; the context lab shows which.",
     "tools/context_plan.py"),
    ("helpers", "Deterministic helpers", "res",
     "Standard-library scripts with fixed inputs and outputs: contrast, design data, repo maps, pattern cards, artifact and freshness validators.",
     "docs/components.md"),
    ("artifacts", "Shared artifacts", "res",
     "Task plans, requirements, evidence records and hand-offs, each owned by one capability and validated for structure (not wisdom).",
     "docs/capability-coordination.md"),
    ("verify", "Verification gate", "gate",
     "Required checks chosen by category and platform, evidence for each passed check, and a completion status that is capped when a check cannot run.",
     "docs/quality-governor.md"),
    ("flux", "Titan Flux", "rail",
     "Context policy across every phase: search first, bounded output, no repeated reads. A policy, not a token meter.",
     "docs/titan-flux.md"),
    ("memory", "Titan Memory", "rail",
     "Opt-in, local, reviewable project notes for continuity between sessions. Never secrets or transcripts.",
     "docs/titan-memory.md"),
    ("connect", "Titan Connect", "dist",
     "package.py, install.py and doctor.py: build five formats, install with preview and a manifest, check files read-only.",
     "docs/titan-connect.md"),
    ("surfaces", "Grok surfaces", "dist",
     "Terminal UI, Agents Window, Cloud Agents and Grok Bot (a pasted text kit).",
     "docs/compatibility-matrix.md"),
]


def page_capabilities(d: dict) -> str:
    caps = d["capabilities"]
    tabs = "".join(
        f'<button type="button" role="tab" id="tab-{e(c["id"])}" aria-controls="cap-{e(c["id"])}" aria-selected="{"true" if i == 0 else "false"}"'
        f'{"" if i == 0 else NOT_TABBABLE}><span class="num">{i:02d}</span> {e(c["name"])}</button>'
        for i, c in enumerate(caps, 1))
    names = {c["id"]: c["name"] for c in caps}
    panels = []
    for c in caps:
        li = lambda xs: "".join(f"<li>{e(x)}</li>" for x in xs or []) or "<li>None</li>"
        scripts = "".join(f'<li><code>{e(s["file"].split("/")[-1])}</code> {e(s["summary"])}</li>' for s in c["scripts"]) \
            or "<li>No helper scripts: this skill is instructions and references only.</li>"
        related = ", ".join(names[x] for x in (c["depends_on"] or []) + (c["optional"] or []) if x in names) or "None declared"
        panels.append(f"""
<section class="cap-panel" role="tabpanel" id="cap-{e(c['id'])}" aria-labelledby="tab-{e(c['id'])}" tabindex="0">
  <header class="cap-head"><h3>{e(c['name'])}</h3><p class="cap-meta"><span class="status status-supported"><span aria-hidden="true">●</span> {e(c['status'].title())}</span>
  <code>skills/{e(c['skill'])}</code> · {c['reference_count']} reference entries · loads up front at {e((c['load_from_profile'] or 'eco').upper())} and above</p></header>
  <p class="cap-purpose-lg">{e(c['purpose'])}</p>
  <div class="cap-grid">
    <div><h4>Activates for</h4><ul>{li(c['activate_when'])}</ul></div>
    <div><h4>Stays out when</h4><ul>{li(c['skip_when'])}</ul></div>
    <div><h4>Produces</h4><ul>{li(c['outputs'])}</ul></div>
    <div><h4>Verified by</h4><ul>{li(c['verification'])}</ul></div>
    <div class="wide"><h4>Deterministic tools</h4><ul class="tool-list">{scripts}</ul></div>
    <div class="wide"><h4>Context loading</h4><p>{e(c['resources'])}</p></div>
    <div><h4>Task categories</h4><p class="tags">{'All categories' if c['categories'] == ['*'] else ' '.join(f'<span class="tag">{e(x)}</span>' for x in c['categories'] or [])}</p></div>
    <div><h4>Works with</h4><p>{e(related)}</p></div>
    <div class="wide limits"><h4>Known limitations</h4><ul>{li(c['limitations'])}</ul></div>
  </div>
</section>""")
    arch_buttons = "".join(
        f'<button type="button" class="arch-node arch-{e(kind)}" data-node="{e(nid)}" aria-pressed="false" aria-controls="arch-detail">{e(name)}</button>'
        for nid, name, kind, _t, _s in ARCH_NODES)
    arch_text = "".join(f'<div id="arch-{e(nid)}"><dt>{e(name)}</dt><dd>{e(text)} <span class="src">Source: {repo_link(d, src)}</span></dd></div>'
                        for nid, name, _k, text, src in ARCH_NODES)
    adv = [
        ("Strategic execution", "route.py recommends a strategy (direct, debug, measure-first, architect, discover, incremental, staged, explore) from structured metadata and, with --phases, groups capabilities and references by task phase.",
         "python3 tools/route.py task.json --phases", "It does not read the request; the host still judges whether the metadata is right."),
        ("Repository intelligence", "repo_map.py builds a bounded import graph, entry points, test links and conventions, and lists likely dependents of a change with --impact.",
         "python3 skills/titan-engineering/scripts/repo_map.py ROOT --impact PATH", "Python imports are parsed with ast; JS/TS imports are approximate. No dependents found is not proof."),
        ("Reliability", "patterns.py returns pattern cards and failure modes only when a tag matches, each with the reason it was selected; artifacts.py validates state models.",
         "python3 skills/titan-engineering/scripts/patterns.py select --tag form", "Reference reasoning, not guaranteed solutions."),
        ("Visual intelligence", "static_check.py reports source-level HTML/CSS findings classed objective or candidate; design.py keeps a bounded refinement queue; the probes render local pages.",
         "python3 skills/titan-design/scripts/static_check.py DIR", "Static checks see source text only. No findings does not mean a design is good or accessible."),
        ("Precision", "artifacts.py checks requirement records (priority, source, criteria, evidence) and cross-checks them against an acceptance contract.",
         "python3 skills/titan-verify/scripts/artifacts.py requirements FILE", "A valid trace is well-formed, not correct."),
        ("Continuity", "freshness.py records which files evidence was gathered from and flags evidence that is stale after a change; hand-offs carry a bounded delta.",
         "python3 skills/titan-verify/scripts/freshness.py check FILE", "Freshness is about file content, not whether the evidence was genuine."),
    ]
    adv_html = "".join(f'<article class="mech"><h3>{e(t)}</h3><p>{e(w)}</p>{cmd(c)}<p class="limit"><span>Limit</span> {e(l)}</p></article>'
                        for t, w, c, l in adv)
    body = f"""
<section class="page-intro"><div class="wrap">
  <p class="kicker">Capabilities</p>
  <h1>Specialist intelligence, loaded by need</h1>
  <p class="lede">Nine skills, all implemented. Each one states when it activates, when it stays out, what it produces, how it is
  verified and what it cannot do. This page is generated from <code>skills/titan-core/registry.json</code>.</p>
</div></section>

<section class="band" aria-labelledby="explorer"><div class="wrap">
  {section_head('01', 'Intelligence explorer', 'explorer')}
  <div class="explorer" data-tabs>
    <div class="tablist" role="tablist" aria-label="Capabilities">{tabs}</div>
    <div class="panels">{''.join(panels)}</div>
  </div>
</div></section>

<section class="band band-arch" aria-labelledby="architecture"><div class="wrap">
  {section_head('02', 'Architecture', 'architecture', 'How a task travels through the framework. Select a part to read what it does. This is the designed structure, not a live execution trace.')}
  <div class="arch" data-arch>
    <div class="arch-diagram" role="group" aria-label="Architecture parts">{arch_buttons}</div>
    <div id="arch-detail" class="arch-detail" aria-live="polite"><p class="arch-hint">Select a part of the diagram.</p></div>
  </div>
  <details class="text-equivalent"><summary>Text description of the architecture</summary><dl class="arch-text">{arch_text}</dl></details>
</div></section>

<section class="band" aria-labelledby="advanced"><div class="wrap">
  {section_head('03', 'Advanced mechanisms', 'advanced', 'Added in milestones 08 and 09. Local, deterministic and bounded. None has been measured on a live agent, so none is claimed to make the model smarter.')}
  <div class="mechs">{adv_html}</div>
  <p class="fineprint">Commands are run from a TitanSkills checkout. Words in capitals (ROOT, PATH, DIR, FILE) are placeholders. Details: <a href="docs/advanced-intelligence.html">Advanced intelligence</a>.</p>
</div></section>
"""
    return layout(d, "capabilities.html", "Capabilities",
                  "Explore TitanSkills's nine Agent Skills, the architecture that routes a task to them, and the deterministic mechanisms behind them.",
                  body, "capabilities", data_blocks=json_block("arch-nodes", {nid: {"name": n, "text": t, "src": s} for nid, n, _k, t, s in ARCH_NODES}))


# ---------------------------------------------------------------- playground

def page_playground(d: dict) -> str:
    cats = d["categories"]
    opts = lambda xs, sel=None: "".join(f'<option value="{e(x)}"{" selected" if x == sel else ""}>{e(x)}</option>' for x in xs)
    tags = d["patterns"]["tags"]
    pd = d["patterns"]
    pat_cards = "".join(
        f'<article class="pcard" id="pat-{e(pid)}" data-pid="{e(pid)}"><h3>{e(p["title"])}</h3><p>{e(p["problem"])}</p>'
        f'<dl class="spec"><dt>Approach</dt><dd>{e(p["approach"])}</dd><dt>Common mistakes</dt><dd>{e("; ".join(p.get("common_mistakes", [])))}</dd>'
        f'<dt>Verify</dt><dd>{e(p["verification"])}</dd><dt>Not when</dt><dd>{e(p.get("not_when", ""))}</dd></dl></article>'
        for pid, p in pd["patterns"].items())
    fm_cards = "".join(
        f'<article class="pcard fm" id="fm-{e(fid)}" data-fid="{e(fid)}"><h3>{e(f["condition"])}</h3><p>{e(f["symptom"])}</p>'
        f'<dl class="spec"><dt>Cause</dt><dd>{e(f["cause"])}</dd><dt>Prevention</dt><dd>{e(f["prevention"])}</dd>'
        f'<dt>Verify</dt><dd>{e(f["verification"])}</dd><dt>Minimum risk</dt><dd>{e(f["min_risk"])}</dd></dl></article>'
        for fid, f in pd["failure_modes"].items())
    rev = (d["source"].get("revision") or "unknown")[:12]
    body = f"""
<section class="page-intro"><div class="wrap">
  <p class="kicker">Playground</p>
  <h1>Deterministic mechanisms you can operate</h1>
  <p class="lede">No model, no API key, no network. Each demonstration says whether it runs in your browser or shows
  results precomputed by the repository's own Python tools, and what its answer does not establish.</p>
</div></section>

<section class="band" aria-labelledby="routing"><div class="wrap">
  {section_head('01', 'Routing', 'routing', 'Choose structured task metadata. The result is the output of <code>tools/route.py</code> and <code>tools/context_plan.py</code>, precomputed for every combination below at build revision <code>' + e(rev) + '</code>. It is not semantic classification of free text: deciding the metadata is the host agent’s job.')}
  <div class="lab" data-routing>
    <form class="lab-controls" aria-label="Task metadata">
      <label for="rt-category">Category</label><select id="rt-category">{opts(cats, "feature")}</select>
      <label for="rt-complexity">Complexity</label><select id="rt-complexity">{opts(("small", "moderate", "substantial"), "moderate")}</select>
      <label for="rt-risk">Risk</label><select id="rt-risk">{opts(("low", "high"), "low")}</select>
      <label for="rt-quality">Quality bar</label><select id="rt-quality">{opts(("standard", "premium"), "standard")}</select>
    </form>
    <div class="lab-output" aria-live="polite" data-route-out>
      <noscript><p>Turn on JavaScript to explore routes here, or run <code>python3 tools/route.py task.json --phases</code> in a checkout.</p></noscript>
    </div>
  </div>
  <p class="fineprint">Platform is the generic profile; host capability overrides are not set. Other fields (uncertainty, budget, platform) change routes too and are available in the command-line tool. Planned instructions here exclude specialist modes (the mode a host picks adds its references), so the <a href="context.html">context lab</a> routes, which include modes, are larger.</p>
</div></section>

<section class="band band-contrast" aria-labelledby="contrast"><div class="wrap">
  {section_head('02', 'Contrast laboratory', 'contrast', 'A browser port of <code>skills/titan-design/scripts/contrast.py</code> (WCAG 2.2 relative luminance and contrast ratio). It runs locally as you type.')}
  <div class="lab lab-contrast" data-contrast>
    <form class="lab-controls" aria-label="Colours">
      <label for="c-fg">Text colour</label><div class="color-field"><input id="c-fg" type="color" value="#ece8dc"><input id="c-fg-hex" type="text" value="#ECE8DC" spellcheck="false" autocomplete="off" aria-describedby="c-format"></div>
      <label for="c-bg">Background</label><div class="color-field"><input id="c-bg" type="color" value="#0e0f0c"><input id="c-bg-hex" type="text" value="#0E0F0C" spellcheck="false" autocomplete="off" aria-describedby="c-format"></div>
      <p id="c-format" class="hint">Hex only here: #rgb, #rgba, #rrggbb or #rrggbbaa. Alpha is composited over the background.</p>
      <button type="button" class="button button-small" data-swap>Swap colours</button>
    </form>
    <div class="lab-output" aria-live="polite">
      <div class="specimen" data-specimen><p class="specimen-lg">Same model. Greater power.</p><p class="specimen-sm">Body text at 16 pixels needs at least 4.5 to 1.</p></div>
      <p class="ratio"><span data-ratio>16.31</span><span class="ratio-unit">: 1</span></p>
      <ul class="thresholds" data-thresholds></ul>
      <p class="hint" data-contrast-error role="status"></p>
    </div>
  </div>
  <p class="fineprint" data-parity>Parity: the page checks its port against {len(d['contrast'])} ratios computed by <code>contrast.py</code> at build time.</p>
  <p class="fineprint">The ratio is shown rounded down to two decimals so a failing pair never displays as passing; the comparison uses the unrounded value. Flat colours only. Gradients, images and text over unknown backgrounds need checking at their worst point. Passing contrast is one WCAG criterion, not accessibility compliance.</p>
</div></section>

<section class="band" aria-labelledby="patterns"><div class="wrap">
  {section_head('03', 'Engineering pattern explorer', 'patterns', f"{len(pd['patterns'])} pattern cards and {len(pd['failure_modes'])} failure modes from <code>skills/titan-engineering/data</code>. Selection is the output of <code>patterns.py select</code>, precomputed per tag and risk: an entry appears only when a tag matches, with the reason.")}
  <div class="lab" data-patterns>
    <form class="lab-controls" aria-label="Pattern selection">
      <label for="pt-tag">Tag</label><select id="pt-tag">{opts(tags, "form")}</select>
      <label for="pt-risk">Risk</label><select id="pt-risk">{opts(("low", "medium", "high"), "medium")}</select>
    </form>
    <div class="lab-output" aria-live="polite" data-pattern-out></div>
  </div>
  <p class="fineprint">{e(pd['note'])} Failure modes appear only at or above their minimum risk.</p>
  <details class="text-equivalent"><summary>All pattern cards and failure modes</summary>
    <div class="pcards">{pat_cards}{fm_cards}</div></details>
</div></section>
"""
    blocks = (json_block("route-grid", d["routes"]) + json_block("pattern-data", {"selections": pd["selections"]})
              + json_block("contrast-parity", d["contrast"]))
    return layout(d, "playground.html", "Playground",
                  "Operate TitanSkills's deterministic mechanisms in the browser: routing, a WCAG contrast calculator and the engineering pattern explorer. No model or network.",
                  body, "playground", scripts=("contrast.js",), data_blocks=blocks)


# ---------------------------------------------------------------- context lab

def page_context(d: dict) -> str:
    routes = d["context"]
    scale = max(r["expanded"] for r in routes) * 1.04
    radios = "".join(
        f'<label class="route-option"><input type="radio" name="ctx-route" value="{e(r["id"])}"{" checked" if i == 6 else ""}>'
        f'<span class="route-profile p-{e(r["profile"])}">{e(r["profile"].upper())}</span><span class="route-label">{e(re.sub(r"^[A-Z]+ ", "", r["label"]))}</span></label>'
        for i, r in enumerate(routes))
    overview = "".join(
        f'<tr><th scope="row"><span class="route-profile p-{e(r["profile"])}">{e(r["profile"].upper())}</span> {e(re.sub(r"^[A-Z]+ ", "", r["label"]))}</th>'
        f'<td class="n">{fmt(r["initial"])}</td><td class="n">{fmt(r["target"]) if r["target"] else "none"}</td>'
        f'<td>{verdict_cell(r)}</td>'
        f'<td class="n">{fmt(r["phases"].get("first_phase_initial_est_tokens"))}</td><td class="n">{fmt(r["expanded"])}</td>'
        f'<td class="n">{fmt(r["baseline_m08"])}</td></tr>'
        for r in routes)
    panels = []
    for r in routes:
        cap_scale = max(list(r["by_capability"].values()) + [1]) * 1.05
        cap_bars = "".join(
            f'<li class="ctx-row"><span class="ctx-name">{e(CAP_SHORT.get(k, k))}</span>'
            f'{bar_svg([("c", v, "ok")], None, int(cap_scale), CAP_SHORT.get(k, k) + ": " + fmt(v) + " estimated tokens")}'
            f'<span class="ctx-num">{fmt(v)}</span></li>' for k, v in sorted(r["by_capability"].items(), key=lambda kv: -kv[1]))
        ph = r["phases"]
        phase_rows = "".join(
            f'<tr><th scope="row">{e(p["phase"])}</th><td class="n">{fmt(p["required_est_tokens"])}</td><td class="n">{fmt(p["conditional_est_tokens"])}</td>'
            f'<td class="n">{fmt(p["cumulative_required_est_tokens"])}</td></tr>' for p in ph.get("phases", []))
        req = "".join(f'<li><code>{e(f)}</code><span>{fmt(t)}</span></li>' for f, t in r["required"])
        dfr = "".join(f'<li><code>{e(f)}</code><span>{fmt(t)}</span></li>' for f, t in r["deferred"])
        over = r["target"] and r["initial"] > r["target"]
        panels.append(f"""
<section class="ctx-panel" id="route-{e(r['id'])}" data-route="{e(r['id'])}" aria-labelledby="route-{e(r['id'])}-h">
  <h3 id="route-{e(r['id'])}-h">{e(r['label'])}</h3>
  <p class="task-meta">Task metadata: <code>{e(json.dumps(r['task']))}</code> · capabilities: {e(', '.join(CAP_SHORT[c] for c in r['capabilities']))}</p>
  <div class="ctx-compare">
    <ul class="ctx-list" aria-label="Footprints for this route">
      <li class="ctx-row"><span class="ctx-name">Discovery (always)</span>{bar_svg([("d", r['discovery'], "muted")], r['target'], int(scale), "Discovery " + fmt(r['discovery']))}<span class="ctx-num">{fmt(r['discovery'])}</span></li>
      <li class="ctx-row"><span class="ctx-name">First phase</span>{bar_svg([("f", ph.get('first_phase_initial_est_tokens'), "ok")], r['target'], int(scale), "First phase " + fmt(ph.get('first_phase_initial_est_tokens')))}<span class="ctx-num">{fmt(ph.get('first_phase_initial_est_tokens'))}</span></li>
      <li class="ctx-row"><span class="ctx-name">Initial ({r['files_initial']} files)</span>{bar_svg([("i", r['initial'], "over" if over else "ok")], r['target'], int(scale), "Initial " + fmt(r['initial']))}<span class="ctx-num">{fmt(r['initial'])}</span></li>
      <li class="ctx-row"><span class="ctx-name">Expanded ({r['files_expanded']} files)</span>{bar_svg([("x", r['expanded'], "muted")], r['target'], int(scale), "Expanded " + fmt(r['expanded']))}<span class="ctx-num">{fmt(r['expanded'])}</span></li>
    </ul>
    <p class="fineprint">{('Dashed line: advisory target ' + fmt(r['target']) + (', and this route is over it.' if over else '.')) if r['target'] else 'No advisory target is set for this route.'} Expanded is the ceiling if every on-demand file were also read.</p>
  </div>
  <div class="ctx-detail">
    <div><h4>Initial footprint by capability</h4><ul class="ctx-list compact">{cap_bars}</ul></div>
    <div><h4>By phase</h4><div class="table-wrap" tabindex="0" role="region" aria-label="Footprint by phase"><table><thead><tr><th scope="col">Phase</th><th scope="col">Required</th><th scope="col">On demand</th><th scope="col">Cumulative</th></tr></thead><tbody>{phase_rows}</tbody></table></div>
      <p class="fineprint">{e(ph.get('note', ''))} Phase figures exclude the {fmt(r['discovery'])}-token discovery layer (every skill's name and description), which the initial total includes.</p></div>
  </div>
  <details class="files"><summary>Files: {len(r['required'])} loaded with the route, {len(r['deferred'])} on demand</summary>
    <div class="file-cols"><div><h4>Loaded with the route</h4><ul class="file-list">{req}</ul></div><div><h4>On demand</h4><ul class="file-list">{dfr}</ul></div></div></details>
</section>""")
    body = f"""
<section class="page-intro"><div class="wrap">
  <p class="kicker">Context lab</p>
  <h1>What a route asks the host to read</h1>
  <p class="lede">Planned instruction footprints for the eight documented routes, generated at build time by
  <code>tools/context_plan.py</code> over <code>benchmarks/context/routes.json</code>. Units are estimated tokens:
  characters ÷ 4. They are not tokenizer counts, provider usage or cost.</p>
</div></section>

<section class="band" aria-labelledby="overview"><div class="wrap">
  {section_head('01', 'All routes', 'overview', over_target_sentence(d['context']))}
  <div class="table-wrap" tabindex="0" role="region" aria-label="Context per route"><table class="data">
    <thead><tr><th scope="col">Route</th><th scope="col">Initial</th><th scope="col">Target</th><th scope="col">Status</th><th scope="col">First phase</th><th scope="col">Expanded</th><th scope="col">M08 initial</th></tr></thead>
    <tbody>{overview}</tbody></table></div>
  <p class="fineprint">M08 initial is the recorded baseline in <code>benchmarks/context/baseline-m08.json</code>. Targets come from <code>benchmarks/context/thresholds.json</code>; they are reported, never enforced.</p>
</div></section>

<section class="band" aria-labelledby="inspect"><div class="wrap">
  {section_head('02', 'Inspect a route', 'inspect')}
  <fieldset class="route-picker route-picker-wide" data-ctx-picker><legend>Route</legend>{radios}</fieldset>
  <div class="ctx-panels">{''.join(panels)}</div>
</div></section>
"""
    return layout(d, "context.html", "Context lab",
                  "Planned instruction footprints for TitanSkills's documented routes, by capability and phase, against advisory targets. Estimates, not provider usage.",
                  body, "context")


# ---------------------------------------------------------------- install

ENVS = [
    ("terminal", "Grok Build Terminal", "grok-build-terminal", "skills", "terminal-project"),
    ("agents", "Agents Window", "grok-build-agents-window", "skills", "agents-project"),
    ("cloud", "Cloud Agents", "grok-build-cloud", "skills", "agents-project"),
    ("bot", "Grok Bot", "grok-bot", "bot-kit", None),
    ("manual", "Manual skills", "manual", "skills", None),
]


def page_install(d: dict) -> str:
    dists = {x["id"]: x for x in d["wd"]["distributions"]}
    guide_rows = []
    radios = "".join(f'<label class="env-option"><input type="radio" name="env" value="{e(k)}"{" checked" if i == 0 else ""}>{e(name)}</label>'
                     for i, (k, name, *_r) in enumerate(ENVS))
    for k, name, doc, dist, _scope in ENVS:
        blocks = "".join(cmd(b) for b in d["install"].get(doc, []))
        x = dists[dist]
        guide_rows.append(f"""
<section class="env-panel" id="env-{e(k)}" data-env="{e(k)}" aria-labelledby="env-{e(k)}-h">
  <h3 id="env-{e(k)}-h">{e(name)}</h3>
  <dl class="spec spec-wide">
    <dt>Distribution</dt><dd>{e(x['title'])}: {e(x['choose_when'])}</dd>
    <dt>Environment</dt><dd>{e(x['environment'])}</dd>
    <dt>Prerequisites</dt><dd>{e(x['dependencies'])}</dd>
    <dt>Activation</dt><dd>{e(x['activation'])}</dd>
    <dt>Validated</dt><dd>{e(x['validation'])}</dd>
    <dt>Limits</dt><dd>{e(x['limitations'])}</dd>
  </dl>
  <h4>Commands from the guide</h4>
  {blocks or '<p>This guide has no commands: the steps are manual. Follow the guide.</p>'}
  <p class="fineprint">Verbatim from <a href="docs/install-{e({'grok-build-terminal': 'terminal', 'grok-build-agents-window': 'agents-window', 'grok-build-cloud': 'cloud', 'grok-bot': 'bot', 'manual': 'manual'}[doc])}.html">the {e(name)} guide</a>. Placeholders such as <code>~/my-project</code> stand for your own folders.</p>
</section>""")
    scopes = [s.strip() for s in d["guide"]["distributions"]["skills"]["scopes"].split(",")]
    sel = d["wd"]["selective_installs"]
    sets = [("complete", "Complete framework (all nine skills)", ""), ("design-focused", "Design only", "--skills titan-design"),
            ("engineering-focused", "Engineering set", "--skills titan-core,titan-engineering,titan-verify --with-uses"),
            ("workflow-focused", "Workflow set", "--skills titan-workflow,titan-research,titan-memory --with-uses")]
    for key, _label, flags in sets[1:]:
        if not sel[key].startswith(flags):
            raise ValueError(f"selective install text for {key} no longer starts with {flags}: update site_pages.py")
    set_opts = "".join(f'<option value="{e(flags)}">{e(label)}</option>' for _k, label, flags in sets)
    set_notes = "".join(f'<li><strong>{e(label)}</strong>: {e(sel[k])}</li>' for k, label, _f in sets)
    scope_opts = "".join(f'<option value="{e(s)}"{" selected" if s == "terminal-project" else ""}>{e(s)}</option>' for s in scopes)
    dist_rows = "".join(f'<tr><th scope="row">{e(x["title"])}</th><td>{e(x["choose_when"])}</td><td>{e(x["validation"])}</td><td>{e(x["limitations"])}</td></tr>'
                        for x in d["wd"]["distributions"])
    bot = d["bot"]
    briefs = "".join(
        f'<details class="brief"><summary><span class="brief-title">{e(m["title"])}</span><span class="brief-meta">{m["words"]} words · from {e(", ".join(m["derived_from"]))}</span></summary>'
        f'<p class="limit"><span>Limit</span> {e(" ".join(m["limitations"]))}</p>{cmd(m["text"], "text", "brief")}</details>'
        for m in bot["modules"])
    body = f"""
<section class="page-intro"><div class="wrap">
  <p class="kicker">Install</p>
  <h1>Install with a preview, verify, remove cleanly</h1>
  <p class="lede">Every command here is taken from the installation guides or built from options the installer defines.
  Nothing on this page runs anything: you copy a command, read it and run it yourself from a TitanSkills checkout.</p>
  <aside class="notice" aria-label="Before you install"><p><strong>Before you install:</strong> TitanSkills is a technical preview.
  The skill layouts follow Grok's published documentation. <a href="usage.html">New here? Start with the how-to guide</a>.</p></aside>
</div></section>

<section class="band" aria-labelledby="choose"><div class="wrap">
  {section_head('01', 'Choose your environment', 'choose')}
  <fieldset class="env-picker" data-env-picker><legend>Where will you use TitanSkills?</legend>{radios}</fieldset>
  <div class="env-panels">{''.join(guide_rows)}</div>
</div></section>

<section class="band band-builder" aria-labelledby="builder"><div class="wrap">
  {section_head('02', 'Build your install command', 'builder', 'For skill folders (Terminal UI, Agents Window, Cursor-compatible folders). Subsets use the existing <code>--skills</code> and <code>--with-uses</code> options; there are no presets.')}
  <div class="lab" data-builder>
    <form class="lab-controls" aria-label="Install options">
      <label for="b-os">Your system</label><select id="b-os"><option value="unix" selected>macOS / Linux (bash, zsh)</option><option value="win">Windows PowerShell</option></select>
      <label for="b-scope">Scope</label><select id="b-scope">{scope_opts}</select>
      <label for="b-project">Project folder</label><input id="b-project" type="text" value="~/my-project" spellcheck="false" autocomplete="off" aria-describedby="b-project-hint">
      <p id="b-project-hint" class="hint">The folder of <em>your</em> project (replace the example). Used by <code>*-project</code> scopes; user scopes install under your home folder instead. Run the commands from the <code>TitanSkills</code> folder.</p>
      <label for="b-set">Skills</label><select id="b-set">{set_opts}</select>
    </form>
    <div class="lab-output" data-builder-out>
      <h3 class="step-h">Preview (writes nothing)</h3><div data-b="plan">{cmd('python3 tools/install.py plan --scope terminal-project --project ~/my-project')}</div>
      <h3 class="step-h">Apply</h3><div data-b="install">{cmd('python3 tools/install.py install --scope terminal-project --project ~/my-project --apply')}</div>
      <h3 class="step-h">Check files (read-only)</h3><div data-b="doctor">{cmd('python3 tools/doctor.py check --scope terminal-project --project ~/my-project')}</div>
      <h3 class="step-h">Remove (preview, then add --apply)</h3><div data-b="uninstall">{cmd('python3 tools/install.py uninstall --scope terminal-project --project ~/my-project')}</div>
    </div>
  </div>
  <ul class="notes">{set_notes}</ul>
  <p class="fineprint">Install into one location only: a second copy can make a host list each skill twice. Updates never overwrite a file you edited unless you choose <code>--on-conflict overwrite</code>, which keeps a backup.</p>
</div></section>

<section class="band" aria-labelledby="formats"><div class="wrap">
  {section_head('03', 'Five distribution formats', 'formats')}
  <div class="table-wrap" tabindex="0" role="region" aria-label="Distribution formats"><table class="data">
  <thead><tr><th scope="col">Format</th><th scope="col">Choose when</th><th scope="col">Validated</th><th scope="col">Limits</th></tr></thead><tbody>{dist_rows}</tbody></table></div>
</div></section>

<section class="band band-bot" aria-labelledby="bot"><div class="wrap">
  {section_head('04', 'Grok Bot text kit', 'bot', 'Grok Bot has no documented SKILL.md import, so the Bot kit is text you paste, not an installation. Paste one brief at a time, ask the Bot to save it as a skill, and review what it saved. Nothing here was pasted into a live Bot by this project.')}
  <div class="briefs">{briefs}</div>
  <details class="brief"><summary><span class="brief-title">Bot-to-Build hand-off template</span><span class="brief-meta">for delegating a build</span></summary>
    <p class="limit"><span>Limit</span> Whether a delegated Cloud Agent receives Bot skills or instructions is undocumented; the hand-off carries everything in its own text.</p>{cmd(bot['handoff'], 'text', 'template')}</details>
  <p class="fineprint">Canonical text: generated from <code>adapters/grok-bot/</code> by <code>python3 tools/package.py build bot-kit --out ./titan-bot-kit</code>. The kit has no scripts, no automatic persistence and no automatic transfer to Cloud Agents.</p>
</div></section>
"""
    return layout(d, "install.html", "Install",
                  "Install TitanSkills safely: choose an environment, preview every file, apply on purpose, check with a read-only doctor, remove cleanly. Includes the Grok Bot text kit.",
                  body, "install")


# ---------------------------------------------------------------- evidence

def page_evidence(d: dict) -> str:
    wd = d["wd"]
    counts = wd["claims"]["counts_by_status"]
    order = ["SUPPORTED", "DOCUMENTED", "UNVERIFIED", "REJECTED"]
    filters = '<button type="button" class="chip" aria-pressed="true" data-filter="all">All</button>' + "".join(
        f'<button type="button" class="chip" aria-pressed="false" data-filter="{s}">{STATUS_MARK[s][0]} {e(s.title())} ({counts.get(s, 0)})</button>' for s in order)
    claims = sorted(d["claims"], key=lambda c: (order.index(c["status"]), c["id"]))
    claim_rows = "".join(
        f'<li class="claim" data-status="{e(c["status"])}"><div class="claim-head">{status_badge(c["status"])}'
        f'<span class="cat">Evidence {e(", ".join(c["evidence_category"]) if isinstance(c["evidence_category"], list) else c["evidence_category"])}</span></div>'
        f'<p class="claim-text">{e(c["claim"])}</p>'
        + (f'<p class="claim-limits"><span>Limits</span> {e(" ".join(c["limitations"]) if isinstance(c.get("limitations"), list) else c.get("limitations", ""))}</p>' if c.get("limitations") else "")
        + "</li>" for c in claims)
    surfaces = [("terminal", "Terminal UI"), ("agents_window", "Agents Window"), ("cloud", "Cloud Agents"), ("bot", "Grok Bot")]
    st = d["compat"]["statuses"]
    compat_rows = "".join(
        f'<tr><th scope="row">{e(r["label"])}</th>' + "".join(
            f'<td><span class="cstat cstat-{COMPAT_CLASS.get(r[s]["status"], "unverified")}">{e(st.get(r[s]["status"], r[s]["status"]).capitalize())}</span></td>'
            for s, _n in surfaces) + "</tr>" for r in d["compat"]["rows"])
    cats = sorted({b["category"] for b in d["catalog"]})
    bfilters = '<button type="button" class="chip" aria-pressed="true" data-bfilter="all">All ({})</button>'.format(len(d["catalog"])) + "".join(
        f'<button type="button" class="chip" aria-pressed="false" data-bfilter="{e(c)}">{e(c.title())} ({sum(1 for b in d["catalog"] if b["category"] == c)})</button>' for c in cats)
    ladder = ["Benchmark prepared", "Fixture validated locally", "Reference checks validated", "Live model run", "Comparative result verified"]

    def bench_stage(b: dict) -> int:
        return 3 if b.get("local_validation_category") in ("B", "C") else 2

    bench_rows = "".join(
        f'<li class="bench" data-bcat="{e(b["category"])}"><div class="bench-head"><span class="bench-id">{e(b["id"])}</span>'
        f'<span class="tag">{e(b["category"])}</span><span class="tag">scope {e(b.get("scope_level", "?"))}</span><span class="tag">{e(b.get("split", ""))}</span></div>'
        f'<h3>{e(b.get("title", b["id"]))}</h3><p>{e(b.get("purpose", ""))}</p>'
        f'<dl class="spec"><dt>Environment</dt><dd>{e(b.get("required_environment", ""))}</dd><dt>Acceptance</dt><dd>{e(b.get("acceptance_criteria", ""))}</dd>'
        f'<dt>Status</dt><dd>{e(b.get("evidence_status", ""))}</dd></dl>'
        f'<ol class="ladder" aria-label="Evidence stages">' + "".join(
            f'<li class="{"done" if i < bench_stage(b) else "todo"}"><span class="sr-only">{"Done: " if i < bench_stage(b) else "Not done: "}</span>{e(s)}</li>'
            for i, s in enumerate(ladder)) + "</ol></li>"
        for b in d["catalog"])
    reg = d["register"]
    reg_rows = "".join(
        f'<tr data-status="{e(x["status"])}"><th scope="row">{e(x["id"])}</th><td>{e(x["title"])}</td><td>{e(x.get("priority", ""))}</td><td><span class="rstat rstat-{e(x["status"])}">{e(x["status"])}</span></td></tr>'
        for x in reg if x["status"] != "fixed")
    reg_counts = wd["improvement_register"]["counts_by_status"]
    rel = d["release"]
    t = d["tests"]
    body = f"""
<section class="page-intro"><div class="wrap">
  <p class="kicker">Evidence</p>
  <h1>What is verified, and what is not</h1>
  <p class="lede">Everything below comes from records in the repository. Static, deterministic and synthetic checks exist;
  live runtime and live comparative evidence do not. Larger test counts are not evidence that a model becomes smarter.</p>
</div></section>

<section class="band" aria-labelledby="dashboard"><div class="wrap">
  {section_head('01', 'Technical validation', 'dashboard')}
  <div class="dash">
    <article class="dash-card"><h3>Current release</h3><p class="big">{e(wd['project']['version'])}</p>
      <p>Technical preview. Unsigned. Not published as a release; <a href="releases.html">artifacts and checksums</a>.</p></article>
    <article class="dash-card"><h3>Local validation</h3><p class="big">{t['defined']}</p>
      <p>test methods defined in {t['files']} files (a count of source, not a run result). The suite runs locally on Python {e(', '.join(wd['validation']['python_tested']))}; <code>tools/clean_clone.py</code> runs it from a fresh clone.</p></article>
    <article class="dash-card"><h3>Operating systems</h3><p class="big">Linux</p>
      <p>Windows and macOS are untested. Static rules reject Windows-reserved and case-colliding file names; that is not OS testing.</p></article>
    <article class="dash-card"><h3>Remote CI</h3><p class="big">No result</p>
      <p>Every recorded GitHub Actions run failed to start (account billing). No remote CI pass is claimed.</p></article>
    <article class="dash-card"><h3>Distribution integrity</h3><p class="big">{len(rel['artifacts'])} formats</p>
      <p>Byte-reproducible zips with SHA-256 checksums, rebuilt and verified when this site was built.</p></article>
    <article class="dash-card"><h3>Live Grok</h3><p class="big">Unverified</p>
      <p>No Grok host has been observed loading TitanSkills. Model-level effects are unmeasured.</p></article>
  </div>
</div></section>

<section class="band" aria-labelledby="categories"><div class="wrap">
  {section_head('02', 'Evidence categories', 'categories', 'From <code>docs/evaluation-framework.md</code>. A claim is supported only by A, B or C evidence that exists in the repository.')}
  <ol class="ecats">
    <li class="have"><span class="ecat">A</span><h3>Static</h3><p>Files, schemas, metadata and structure.</p><p class="state">Produced</p></li>
    <li class="have"><span class="ecat">B</span><h3>Deterministic</h3><p>Local scripts with fixed inputs and outputs.</p><p class="state">Produced</p></li>
    <li class="have"><span class="ecat">C</span><h3>Synthetic scenario</h3><p>Invented inputs that probe a validator; always labelled synthetic.</p><p class="state">Produced</p></li>
    <li class="have"><span class="ecat">D</span><h3>Documentation-supported</h3><p>An official source says so; not tested here.</p><p class="state">Recorded with source and date</p></li>
    <li class="missing"><span class="ecat">E</span><h3>Live runtime</h3><p>TitanSkills observed working in a real Grok host.</p><p class="state">None exists</p></li>
    <li class="missing"><span class="ecat">F</span><h3>Live comparative</h3><p>Matched runs of two arms with the same model.</p><p class="state">None exists</p></li>
  </ol>
</div></section>

<section class="band" aria-labelledby="claims"><div class="wrap">
  {section_head('03', 'Claims registry', 'claims', f"All {sum(counts.values())} claims from <code>docs/claims-registry.json</code>, with their limits. Unverified and rejected claims stay listed so they are not reintroduced as fact.")}
  <div data-claims><div class="chips" role="group" aria-label="Filter claims by status">{filters}</div>
  <p class="filter-count" data-claims-count role="status"></p>
  <ul class="claims">{claim_rows}</ul></div>
</div></section>

<section class="band" aria-labelledby="compatibility"><div class="wrap">
  {section_head('04', 'Compatibility', 'compatibility', f"From <code>distribution/compat.json</code> (sources inspected {e(d['compat']['inspected'])}). Live-verified cells: {wd['compatibility']['live_verified_rows']}. Package structure validation is not runtime compatibility.")}
  <div class="table-wrap" tabindex="0" role="region" aria-label="Compatibility matrix"><table class="data compat">
    <thead><tr><th scope="col">Mechanism</th>{''.join(f'<th scope="col">{e(n)}</th>' for _s, n in surfaces)}</tr></thead><tbody>{compat_rows}</tbody></table></div>
  <p class="fineprint">Full notes and sources: <a href="docs/compatibility-matrix.html">compatibility matrix</a>.</p>
</div></section>

<section class="band" aria-labelledby="benchmarks"><div class="wrap">
  {section_head('05', 'Benchmark catalog', 'benchmarks', f"{len(d['catalog'])} prepared tasks from <code>benchmarks/suites/catalog.json</code>. None has been run against a real agent, so there is no leaderboard and no result. Reference solutions stay in the repository.")}
  <div data-bench><div class="chips" role="group" aria-label="Filter benchmarks by category">{bfilters}</div>
  <p class="filter-count" data-bench-count role="status"></p>
  <ul class="benches">{bench_rows}</ul></div>
</div></section>

<section class="band" aria-labelledby="register"><div class="wrap">
  {section_head('06', 'Open questions', 'register', f"From <code>docs/improvement-register.json</code>: {reg_counts.get('open', 0)} open, {reg_counts.get('partly-fixed', 0)} partly fixed, {reg_counts.get('fixed', 0)} fixed. Open items are not closed by documentation or by this website.")}
  <div class="table-wrap" tabindex="0" role="region" aria-label="Open and partly fixed improvement items"><table class="data">
    <thead><tr><th scope="col">ID</th><th scope="col">Item</th><th scope="col">Priority</th><th scope="col">Status</th></tr></thead><tbody>{reg_rows}</tbody></table></div>
</div></section>
"""
    return layout(d, "evidence.html", "Evidence",
                  "TitanSkills's evidence: technical validation, evidence categories, every claim with its status and limits, compatibility, the benchmark catalog and open questions.",
                  body, "evidence")


# ---------------------------------------------------------------- releases

def page_releases(d: dict) -> str:
    rel = d["release"]
    rows = "".join(
        f'<tr><th scope="row"><code>{e(a["file"])}</code></th><td>{e(a["title"])}</td><td class="n">{fmt(a["size"])}</td>'
        f'<td><code class="hash">{e(a["sha256"])}</code></td><td>{e(a["signing"])}</td><td>{e(a["intended_environment"])}</td></tr>'
        for a in rel["artifacts"])
    sums = "".join(f"{a['sha256']}  {a['file']}\n" for a in rel["artifacts"])
    src = rel["source"]
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    body = f"""
<section class="page-intro"><div class="wrap">
  <p class="kicker">Releases</p>
  <h1>{e(rel['version'])}</h1>
  <p class="lede">Maturity: {e(rel['maturity'])}. This version has <strong>not been published</strong>: there is no tag, no
  release page and no download link. The table shows what <code>tools/release.py build</code> produces from the source
  revision this site was built from, so you can build the same files yourself and compare.</p>
</div></section>

<section class="band" aria-labelledby="artifacts"><div class="wrap">
  {section_head('01', 'Artifacts', 'artifacts', f"Built and verified in memory when this site was generated, from <code>{e((src.get('revision') or 'unknown')[:12])}</code> ({e(src.get('state', 'unknown'))}). Signing status: unsigned.")}
  <div class="table-wrap" tabindex="0" role="region" aria-label="Release artifacts"><table class="data artifacts">
    <thead><tr><th scope="col">File</th><th scope="col">Distribution</th><th scope="col">Bytes</th><th scope="col">SHA-256</th><th scope="col">Signing</th><th scope="col">Intended environment</th></tr></thead>
    <tbody>{rows}</tbody></table></div>
  <h3 class="step-h">SHA256SUMS</h3>{cmd(sums.rstrip(), 'text', 'SHA256SUMS')}
</div></section>

<section class="band" aria-labelledby="reproduce"><div class="wrap split">
  {section_head('02', 'Build and verify it yourself', 'reproduce', 'Local only: the release tool never publishes, tags, signs or pushes. Two builds of the same source are byte-identical.')}
  <div>{cmd('python3 tools/release.py check')}{cmd('python3 tools/release.py build --out ./groktitan-release')}{cmd('python3 tools/release.py verify ./groktitan-release')}{cmd('python3 tools/release.py rehearse')}</div>
</div></section>

<section class="band band-provenance" aria-labelledby="provenance"><div class="wrap">
  {section_head('03', 'Provenance, in plain terms', 'provenance')}
  <dl class="terms">
    <div><dt>Source revision</dt><dd>The git commit the files were built from. It is recorded in the release manifest.</dd></div>
    <div><dt>Reproducible build</dt><dd>Anyone with the same revision can rebuild byte-identical zips (fixed timestamps, sorted entries). This is tested.</dd></div>
    <div><dt>Checksum</dt><dd>Shows that bytes equal an expected value. Only useful if you got the expected value from a source you trust.</dd></div>
    <div><dt>Publisher authenticity</dt><dd>Proof of who produced the files. A checksum does not give it. <strong>Not available.</strong></dd></div>
    <div><dt>Signature</dt><dd>A cryptographic signature over the files or checksums. <strong>None exists</strong>; nothing here is signed.</dd></div>
    <div><dt>Build attestation</dt><dd>A signed statement of how and where files were built. <strong>None exists.</strong></dd></div>
  </dl>
  <p class="fineprint">More: <a href="docs/provenance.html">provenance</a>, <a href="docs/release-process.html">release process</a>.</p>
</div></section>

<section class="band" aria-labelledby="changes"><div class="wrap">
  {section_head('04', 'Changelog', 'changes')}
  <div class="prose prose-narrow">{site_md.render(_first_release_section(changelog), lambda t: _resolve_from(d, "CHANGELOG.md", t), shift=1).html}</div>
  <p><a class="more" href="docs/changelog.html">Full changelog</a></p>
</div></section>
"""
    return layout(d, "releases.html", "Releases",
                  f"TitanSkills {rel['version']} (technical preview): unpublished, unsigned artifacts with sizes and SHA-256 checksums, and how to rebuild and verify them.",
                  body, "releases")


def _first_release_section(md: str) -> str:
    parts = re.split(r"(?m)^## ", md)
    return "## " + parts[1] if len(parts) > 1 else md


# ---------------------------------------------------------------- security, contribute

def page_security(d: dict) -> str:
    items = [
        ("Preview-first installation", "install.py writes nothing without --apply and shows every file it would create, replace or keep."),
        ("Managed-file ownership", "An install manifest lists what TitanSkills wrote, with checksums. Update and uninstall touch only listed, unchanged files; files you edited are kept and named."),
        ("Checksum verification", "Packages carry an inventory; release files carry SHA-256 checksums. Checksums detect change; they do not authenticate a publisher."),
        ("Read-only diagnostics", "doctor.py reads the folder you name and changes nothing. It never searches your home folder or prints environment variables."),
        ("Bounded repository inspection", "Repository helpers read files with size and count limits and never execute project code."),
        ("Local deterministic utilities", "Standard-library Python with no network calls, telemetry or credential access. Only two files in the repository start processes, with fixed argument lists."),
        ("Candidate execution is not sandboxed", "When acceptance tests run candidate code, it runs as you with your files and network. Use a disposable environment you control; TitanSkills does not provide isolation."),
        ("Heuristic secret detection", "The importer's secret scan is a screen: encoded, split or novel secrets can pass, and ordinary text can be flagged."),
        ("Unsigned artifacts", "No signatures or build attestations exist."),
        ("Remaining race windows", "Between re-hashing and writing a file, a concurrent change is still possible; the standard library offers no portable race-free operations."),
        ("Internal audit only", "The audit in docs/security-audit.md was done inside the project. No independent audit or certification exists."),
    ]
    rows = "".join(f'<li><h3>{e(t)}</h3><p>{e(x)}</p></li>' for t, x in items)
    body = f"""
<section class="page-intro"><div class="wrap">
  <p class="kicker">Security and trust</p>
  <h1>Trust boundaries, stated plainly</h1>
  <p class="lede">TitanSkills's skills are instructions for an agent that already has your permissions. They must never tell it to
  override host instructions, permissions or approvals. Its tools are local and read before they write. Here is what that
  protects, and what it does not.</p>
</div></section>
<section class="band" aria-labelledby="boundaries"><div class="wrap">
  {section_head('01', 'Mechanisms and limits', 'boundaries')}
  <ul class="trust">{rows}</ul>
</div></section>
<section class="band" aria-labelledby="site-privacy"><div class="wrap split">
  {section_head('02', 'This website', 'site-privacy')}
  <div class="prose"><p>Static files only. A Content Security Policy blocks every network connection from scripts (<code>connect-src 'none'</code>), and there are no analytics, cookies, third-party scripts, remote fonts or forms that send data. Playground inputs stay in your browser tab. Documentation is rendered from Markdown with all HTML escaped.</p></div>
</div></section>
<section class="band" aria-labelledby="report"><div class="wrap split">
  {section_head('03', 'Reporting a vulnerability', 'report')}
  <div class="prose"><p>Read <a href="docs/security-policy.html">the security policy</a> first. Private vulnerability reporting on GitHub has not been confirmed as enabled for this repository; until it is, the policy explains what to do. Do not post exploit details in a public issue.</p>
  <p>Further reading: <a href="docs/security-architecture.html">security architecture</a>, <a href="docs/provenance.html">provenance</a>.</p></div>
</div></section>
"""
    return layout(d, "security.html", "Security",
                  "TitanSkills's security model: preview-first installs, managed files, read-only diagnostics and local tools, with the limits that remain (no sandbox, no signing, internal audit only).",
                  body, "")


def page_contribute(d: dict) -> str:
    ways = [
        ("Real-world results", "Run a benchmark or a compatibility check on a Grok host you are allowed to use and share the result.", "docs/contributing.html"),
        ("Compatibility reports", "Tell us what a Grok surface did with the skills: discovered, activated, ignored. Include versions and dates.", "docs/contributing.html"),
        ("Deterministic utilities", "Small standard-library tools with fixed inputs, tests for every rule and honest limits.", "docs/components.html"),
        ("Specialist knowledge", "Sharper references, pattern cards or failure modes, within the 2,000-word limit for each SKILL.md.", "docs/skill-authoring.html"),
        ("Design diagnostics", "Objective checks that a probe or static check can make, separated from judgment.", "docs/titan-design.html"),
        ("Documentation", "Corrections, clearer installation steps, a better troubleshooting entry. Keep examples real: commands are checked.", "docs/getting-started.html"),
        ("Security", "Findings with a reproduction and a regression test. Read the policy before reporting.", "docs/security-policy.html"),
    ]
    rows = "".join(f'<li><h3><a href="{e(href)}">{e(t)}</a></h3><p>{e(x)}</p></li>' for t, x, href in ways)
    body = f"""
<section class="page-intro"><div class="wrap">
  <p class="kicker">Contribute</p>
  <h1>Make TitanSkills measurable</h1>
  <p class="lede">No subscription or API credits are needed to contribute code, documentation or checks. Live evaluations need
  access you already have and are allowed to use. There is no large community yet; every careful contribution matters.</p>
</div></section>
<section class="band" aria-labelledby="ways"><div class="wrap">
  {section_head('01', 'Where help counts', 'ways')}
  <ul class="ways">{rows}</ul>
</div></section>
<section class="band" aria-labelledby="dev"><div class="wrap split">
  {section_head('02', 'Run the checks', 'dev', 'Standard-library Python 3.11 or newer. Run these from a checkout before opening a pull request.')}
  <div>{cmd('python3 -m unittest discover -s tests')}{cmd('python3 tools/validate_skills.py --strict-spec')}{cmd('python3 tools/clean_clone.py')}{cmd('python3 tools/titan_site.py check')}</div>
</div></section>
<section class="band" aria-labelledby="rules"><div class="wrap split">
  {section_head('03', 'House rules', 'rules')}
  <div class="prose"><ul>
  <li>No unsupported claims: numbers and "works on" statements need a result file or a dated official source.</li>
  <li>Never weaken a test or a benchmark to make TitanSkills look better.</li>
  <li>No network calls, telemetry, credential access or auto-executing scripts.</li>
  <li>Do not copy third-party text or code; record approved reuse first.</li></ul>
  <p>Full guide: <a href="docs/contributing.html">CONTRIBUTING</a>. Source: <a href="{e(d['wd']['project']['repository'])}" rel="noopener">GitHub repository</a>.</p></div>
</div></section>
"""
    return layout(d, "contribute.html", "Contribute",
                  "How to contribute to TitanSkills: runtime evidence, compatibility reports, deterministic tools, specialist knowledge, documentation and security.",
                  body, "")


# ---------------------------------------------------------------- docs portal

def doc_map() -> dict[str, str]:
    return {src: slug for _g, items in DOC_GROUPS for slug, src in items}


def _resolve_from(d: dict, src: str, target: str, prefix: str = "docs/") -> str | None:
    """Map a Markdown link in `src` to a site page, an anchor, or the file on GitHub."""
    if target.startswith(("http://", "https://")):
        return target if target.startswith("https://") else None
    if target.startswith("#"):
        return target
    path, _, frag = target.partition("#")
    base = (ROOT / src).parent
    try:
        rel = (base / path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return None
    dm = doc_map()
    if rel in dm:
        return f"{prefix}{dm[rel]}.html" + (f"#{frag}" if frag else "")
    if (ROOT / rel).exists():
        kind = "tree" if (ROOT / rel).is_dir() else "blob"
        return f"{d['wd']['project']['repository']}/{kind}/main/{rel}" + (f"#{frag}" if frag else "")
    return None


def page_docs(d: dict) -> dict[str, str]:
    out = {}
    flat = [(g, slug, src) for g, items in DOC_GROUPS for slug, src in items if (ROOT / src).is_file()]
    rendered = {}
    search = []
    for g, slug, src in flat:
        r = site_md.render((ROOT / src).read_text(encoding="utf-8"), lambda t, s=src: _resolve_from(d, s, t, prefix=""))
        rendered[slug] = (g, src, r)
        for heading, anchor, text in r.sections:
            search.append({"t": r.title or slug, "h": heading, "u": f"{slug}.html" + (f"#{anchor}" if anchor else ""),
                           "x": re.sub(r"\s+", " ", text)[:600]})
    out["assets/search-index.js"] = ("window.TITAN_SEARCH = " + json.dumps(search, ensure_ascii=False, separators=(",", ":"))
                                     .replace("</", "<\\/") + ";\n")

    def sidebar(current: str) -> str:
        groups = []
        for g, items in DOC_GROUPS:
            lis = "".join(
                f'<li><a href="{e(slug)}.html"{ARIA_CURRENT if slug == current else ""}>{e(rendered[slug][2].title or slug)}</a></li>'
                for slug, src in items if slug in rendered)
            groups.append(f'<li class="side-group"><span class="side-label">{e(g)}</span><ul>{lis}</ul></li>')
        return f'<nav class="doc-side" aria-label="Documentation"><ul>{"".join(groups)}</ul></nav>'

    search_box = ('<div class="doc-search" data-search><label for="doc-q">Search documentation</label>'
                  '<input id="doc-q" type="search" placeholder="Try: uninstall, contrast, profiles" autocomplete="off" spellcheck="false" aria-describedby="doc-q-status">'
                  '<p id="doc-q-status" class="hint" role="status" data-search-status>Type at least two characters.</p><ol class="search-results" data-search-results></ol></div>')
    order = [s for _g, s, _src in flat]
    for i, slug in enumerate(order):
        g, src, r = rendered[slug]
        toc = "".join(f'<li class="toc-h{h.level}"><a href="#{e(h.anchor)}">{e(h.text)}</a></li>' for h in r.headings if h.level <= 3)
        prev_l = f'<a class="pn prev" href="{e(order[i - 1])}.html"><span>Previous</span>{e(rendered[order[i - 1]][2].title)}</a>' if i else "<span></span>"
        next_l = f'<a class="pn next" href="{e(order[i + 1])}.html"><span>Next</span>{e(rendered[order[i + 1]][2].title)}</a>' if i + 1 < len(order) else "<span></span>"
        body = f"""
<div class="wrap doc-layout">
  <aside class="doc-aside">{search_box}{sidebar(slug)}</aside>
  <article class="doc">
    <nav aria-label="Breadcrumb" class="crumbs"><ol><li><a href="index.html">Docs</a></li><li>{e(g)}</li><li aria-current="page">{e(r.title or slug)}</li></ol></nav>
    <h1>{e(r.title or slug)}</h1>
    <p class="doc-source">Source: {repo_link(d, src)}</p>
    {f'<details class="doc-toc" open><summary>On this page</summary><ol>{toc}</ol></details>' if toc else ''}
    <div class="prose">{r.html}</div>
    <nav class="prevnext" aria-label="Previous and next">{prev_l}{next_l}</nav>
  </article>
</div>"""
        desc = (r.sections[0][2] if r.sections else r.title)[:150].rsplit(" ", 1)[0] + "…"
        out[f"docs/{slug}.html"] = layout(d, f"docs/{slug}.html", r.title or slug, desc, body, "docs", scripts=("search-index.js",))
    groups_html = "".join(
        f'<section class="doc-group"><h2 id="g-{site_md.slugify(g)}">{e(g)}</h2><ul>' + "".join(
            f'<li><a href="{e(slug)}.html">{e(rendered[slug][2].title)}</a><span>{e(src)}</span></li>' for slug, src in items if slug in rendered)
        + "</ul></section>" for g, items in DOC_GROUPS)
    body = f"""
<section class="page-intro"><div class="wrap">
  <p class="kicker">Documentation</p>
  <h1>Documentation</h1>
  <p class="lede">The repository's Markdown, rendered here with working links and local search. Each page names its source file;
  the source is canonical. Nothing is sent anywhere when you search.</p>
</div></section>
<section class="band"><div class="wrap doc-home">
  <div id="search">{search_box}</div>
  <div class="doc-groups">{groups_html}</div>
</div></section>"""
    out["docs/index.html"] = layout(d, "docs/index.html", "Documentation",
                                    "TitanSkills documentation: getting started, installation, concepts, the nine skills, evaluation, security, contributing and releases.",
                                    body, "docs", scripts=("search-index.js",))
    return out


def page_404(d: dict) -> str:
    body = """<section class="page-intro"><div class="wrap"><p class="kicker">Not found</p><h1>This page does not exist</h1>
<p class="lede">It may have moved. Try the <a href="index.html">home page</a> or the <a href="docs/index.html">documentation</a>.</p></div></section>"""
    return layout(d, "404.html", "Not found", "The requested TitanSkills page does not exist.", body, "")


def render_all(d: dict) -> dict[str, str | bytes]:
    files: dict[str, str | bytes] = {
        "index.html": page_home(d), "usage.html": page_usage(d), "capabilities.html": page_capabilities(d), "playground.html": page_playground(d),
        "context.html": page_context(d), "install.html": page_install(d),
        "releases.html": page_releases(d), "security.html": page_security(d), "contribute.html": page_contribute(d),
        "404.html": page_404(d),
    }
    files.update(page_docs(d))
    base = d["config"].get("base_url", "").rstrip("/")
    files["robots.txt"] = "User-agent: *\nAllow: /\n" + (f"Sitemap: {base}/sitemap.xml\n" if base else "")
    if base:
        urls = "".join(f"<url><loc>{e(base)}/{e(p)}</loc></url>" for p in sorted(files) if p.endswith(".html") and p != "404.html")
        files["sitemap.xml"] = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n'
    return files
