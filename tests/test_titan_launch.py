"""Titan Launch (Milestone 13): the static website generated from canonical repository data.

The site is built once into a temporary folder. Nothing is served, deployed or fetched; the only process started is
the optional contrast parity check through benchmarks/harness/procs.py (skipped when node is missing).
"""
from __future__ import annotations

import json
import html
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for sub in ("tools", "benchmarks", "benchmarks/harness", "skills/titan-design/scripts", "skills/titan-engineering/scripts"):
    sys.path.insert(0, str(ROOT / sub))

import connect_lib as cl  # noqa: E402
import contrast  # noqa: E402
import procs  # noqa: E402
import route as router  # noqa: E402
import site_md  # noqa: E402
import site_pages  # noqa: E402
import titan_registry as tr  # noqa: E402
import titan_site  # noqa: E402

PAGES = ("index.html", "usage.html", "capabilities.html", "playground.html", "context.html", "install.html",
         "releases.html", "security.html", "contribute.html", "404.html", "docs/index.html")


def script_json(html: str, ident: str):
    m = re.search(rf'<script type="application/json" id="{ident}">(.*?)</script>', html, re.S)
    if not m:
        raise AssertionError(f"no JSON block {ident}")
    return json.loads(m.group(1).replace("<\\/", "</"))


class BuiltSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "site"
        cls.summary = titan_site.build(cls.out)
        cls.html = {p: (cls.out / p).read_text(encoding="utf-8") for p in PAGES}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_all_pages_built_and_check_passes(self):
        for p in PAGES:
            self.assertTrue((self.out / p).is_file(), p)
        self.assertEqual(titan_site.check_site(self.out), [])

    def test_every_page_has_csp_without_network_or_inline_script(self):
        for page in self.out.rglob("*.html"):
            text = page.read_text(encoding="utf-8").replace("&#x27;", "'")
            self.assertIn("connect-src 'none'", text, page.name)
            self.assertIn("script-src 'self'", text, page.name)
            for m in re.finditer(r"<script(?![^>]*\bsrc=)(?![^>]*application/json)[^>]*>", text):
                self.fail(f"inline script in {page.name}: {m.group(0)}")
            self.assertNotRegex(text, r"\son[a-z]+=\"", page.name)
            self.assertNotRegex(text, r"\sstyle=\"", page.name)

    def test_version_and_source_match_the_repository(self):
        version = json.loads((ROOT / "distribution" / "connect.json").read_text(encoding="utf-8"))["version"]
        for p in ("index.html", "releases.html"):
            self.assertIn(version, self.html[p])
        self.assertIn(self.summary["source"]["revision"][:12], self.html["index.html"])

    def test_release_page_lists_unsigned_rebuilt_artifacts_and_no_download_urls(self):
        with tempfile.TemporaryDirectory() as tmp:
            manifest = titan_site.release.build(Path(tmp) / "r")
        page = self.html["releases.html"]
        for a in manifest["artifacts"]:
            self.assertIn(a["file"], page)
            self.assertIn(a["sha256"], page)
            self.assertEqual(a["signing"], "unsigned")
        self.assertNotRegex(page, r'href="[^"]*\.zip"')
        self.assertNotIn("/releases/download", page)
        self.assertNotIn("/releases/tag", page)

    def test_routing_grid_equals_route_py(self):
        grid = script_json(self.html["playground.html"], "route-grid")
        reg = tr.load(cl.SKILLS_DIR / tr.HOME_SKILL / "registry.json")
        self.assertEqual(len(grid["index"]), len(reg["categories"]) * 3 * 2 * 2)
        for key, i in list(grid["index"].items())[::7]:
            cat, cx, risk, q = key.split("|")
            r = router.route({"category": cat, "complexity": cx, "risk": risk, "quality_bar": q}, reg)
            row = grid["results"][i]
            self.assertEqual(row["profile"], r["profile"], key)
            self.assertEqual(row["load"], r["load"], key)
            self.assertEqual(row["primary"], r["capabilities"]["primary"], key)

    def test_context_lab_shows_ir03_honestly(self):
        page = self.html["context.html"]
        lab = titan_site.context_lab(tr.load(cl.SKILLS_DIR / tr.HOME_SKILL / "registry.json"))
        apex = [r for r in lab if r["target"] is not None and r["initial"] > r["target"]]
        self.assertTrue(apex, "the APEX routes over their target must stay visible")
        for r in apex:
            self.assertIn(f'{r["initial"]:,}', page)
            self.assertIn(f'over by {r["initial"] - r["target"]:,}', page)
        self.assertIn("17,756", page)

    def test_pattern_selection_equals_patterns_py(self):
        data = script_json(self.html["playground.html"], "pattern-data")
        pats, fms = titan_site.pattern_lib.load()
        for key in list(data["selections"])[::5]:
            tag, risk = key.split("|")
            r = titan_site.pattern_lib.select(pats, fms, [tag], risk=risk)
            self.assertEqual([x[0] for x in data["selections"][key]["patterns"]], [x["id"] for x in r["patterns"]], key)

    def test_contrast_parity_block_matches_contrast_py(self):
        rows = script_json(self.html["playground.html"], "contrast-parity")
        self.assertEqual(len(rows), len(titan_site.CONTRAST_FIXTURES))
        for row in rows:
            self.assertAlmostEqual(row["ratio"], contrast.contrast_ratio(row["fg"], row["bg"]), places=5)

    def test_install_commands_come_from_the_guides_only(self):
        guides = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "docs" / "installation").glob("*.md"))
        page = self.html["install.html"]
        cmds = re.findall(r'<pre tabindex="0"><code>(python3 tools/[^<]*)</code></pre>', page)
        self.assertTrue(cmds)
        builder = re.search(r"data-builder.*?</section>", page, re.S).group(0)
        for c in cmds:
            for line in c.replace("&#x27;", "'").replace("&quot;", '"').splitlines():
                if line in builder:
                    continue  # builder defaults, rebuilt by app.js from the installer's options
                self.assertIn(line, guides)

    def test_builder_options_use_existing_installer_flags(self):
        import install
        page = self.html["install.html"]
        scopes = re.findall(r'<select id="b-scope">(.*?)</select>', page, re.S)[0]
        for v in re.findall(r'value="([^"]+)"', scopes):
            self.assertIn(v, install.SCOPES)
        names = {p.name for p in cl.SKILLS_DIR.iterdir() if p.is_dir()}
        for opt in re.findall(r'<option value="(--skills [^"]+)"', page):
            for skill in opt.split()[1].split(","):
                self.assertIn(skill, names)

    def test_usage_page_is_linked_first_and_uses_captured_sessions(self):
        self.assertIn('href="usage.html"', self.html["index.html"])
        nav = re.search(r'<nav id="site-nav".*?</nav>', self.html["capabilities.html"], re.S).group(0)
        self.assertLess(nav.index("usage.html"), nav.index("capabilities.html"))
        page = self.html["usage.html"]
        for s in titan_site.collect()["sessions"]:
            self.assertIn(html.escape(s["command"], quote=True), page)
        self.assertEqual(page.count('class="ex-card'), len(titan_site.example_requests()))

    def test_quickstart_has_platform_commands(self):
        page = html.unescape(self.html["usage.html"])
        unix = page[page.index('id="os-unix"'):page.index('id="os-win"')]
        win = page[page.index('id="os-win"'):]
        win = win[:win.index("</ol>")]
        for part in (unix, win):
            self.assertIn("cd TitanSkills", part)
            self.assertIn("grok</code>", part)
        self.assertIn("python3 tools/install.py plan --scope terminal-project --project ~/my-project", unix)
        self.assertIn('python tools/install.py plan --scope terminal-project --project "$HOME\\my-project"', win)
        self.assertNotIn("python3", win)
        self.assertNotIn("Only the third one writes", page)
        self.assertIn('id="b-os"', self.html["install.html"])

    def test_captured_sessions_are_real_and_sanitized(self):
        sessions = {s["id"]: s for s in titan_site.cli_sessions()}
        self.assertEqual(set(sessions), {"plan", "install", "doctor", "uninstall"})
        self.assertIn("Preview only: nothing was written.", sessions["plan"]["output"])
        self.assertIn("HOST_DISCOVERED          not established", sessions["doctor"]["output"])
        self.assertIn("Remaining files: none", sessions["uninstall"]["output"])
        tmp = tempfile.gettempdir()
        for s in sessions.values():
            self.assertNotIn(tmp, s["output"] + s["command"])
            self.assertIn("~/my-project", s["command"])

    def test_walkthrough_matches_route_py(self):
        reg = tr.load(cl.SKILLS_DIR / tr.HOME_SKILL / "registry.json")
        for w in titan_site.collect()["walkthrough"]:
            r = router.route(w["task"], reg)
            self.assertEqual(w["profile"], r["profile"], w["id"])
            self.assertEqual(w["load"], r["load"], w["id"])
            self.assertIn(f'aria-controls="wt-{w["id"]}"', self.html["index.html"])

    def test_over_target_sentence_is_computed(self):
        ctx = titan_site.collect()["context"]
        over = [r for r in ctx if r["target"] and r["initial"] > r["target"]]
        sentence = site_pages.over_target_sentence(ctx)
        self.assertIn(html.escape(sentence.split(" (")[0]), self.html["index.html"])
        self.assertTrue(sentence.startswith({0: "No route", 1: "One route", 2: "Two routes", 3: "Three routes"}.get(len(over), str(len(over)))))
        fake = [{"label": "X a", "target": 10, "initial": 5}]
        self.assertTrue(site_pages.over_target_sentence(fake).startswith("No route is over"))

    def test_motion_respects_reduced_motion_and_has_a_pause(self):
        css = (ROOT / "website" / "src" / "styles.css").read_text(encoding="utf-8")
        js = (ROOT / "website" / "src" / "app.js").read_text(encoding="utf-8")
        self.assertIn("@media (prefers-reduced-motion: reduce)", css)
        # every keyframe animation is declared inside the no-preference block
        start = css.index("@media (prefers-reduced-motion: no-preference)")
        self.assertNotIn("@keyframes", css[:start])
        self.assertIn("prefers-reduced-motion: reduce", js)
        self.assertIn("data-tour", self.html["index.html"])
        self.assertIn("stopTour", js)
        # reveal hiding only applies once the script has added .motion
        for line in css.splitlines():
            if "opacity: 0" in line and ".reveal" in line:
                self.assertIn(".motion", line)

    def test_no_affiliation_or_unverified_claims(self):
        for p, text in self.html.items():
            self.assertIn("Not affiliated", text, p)
            low = text.lower()
            for bad in ("official xai", "in partnership with xai", "official grok skill", "ci passed", "signed release", "verified on windows",
                        "verified on macos", "download now"):
                self.assertNotIn(bad, low, (p, bad))

    def test_sitemap_and_canonical_follow_base_url(self):
        base = json.loads((ROOT / "website" / "site.json").read_text(encoding="utf-8"))["base_url"]
        self.assertTrue(base.startswith("https://"))
        self.assertTrue((self.out / "sitemap.xml").exists())
        self.assertIn(f'rel="canonical" href="{base}/', self.html["index.html"])
        self.assertIn(f"Sitemap: {base}/sitemap.xml", (self.out / "robots.txt").read_text(encoding="utf-8"))
        data = titan_site.collect()
        data["config"] = {"base_url": ""}
        files = site_pages.render_all(data)
        self.assertNotIn("sitemap.xml", files)
        self.assertNotIn('rel="canonical"', files["index.html"])

    def test_brand_assets_present(self):
        for f in ("favicon.svg", "mark.svg", "wordmark.svg", "social-preview.svg", "social-preview.png"):
            self.assertTrue((self.out / "assets" / "brand" / f).is_file(), f)
        self.assertIn("assets/brand/social-preview.png", self.html["index.html"])

    def test_docs_portal_and_search_index(self):
        index = (self.out / "assets" / "search-index.js").read_text(encoding="utf-8")
        self.assertTrue(index.startswith("window.TITAN_SEARCH"))
        for _group, items in site_pages.DOC_GROUPS:
            for slug, src in items:
                if (ROOT / src).is_file():
                    self.assertTrue((self.out / "docs" / f"{slug}.html").is_file(), slug)

    def test_no_untested_or_unverified_wording_on_main_pages(self):
        for p in ("index.html", "usage.html", "install.html", "capabilities.html", "context.html"):
            low = self.html[p].lower()
            for bad in ("untested", "not verified", "live grok behaviour unverified", "tested on linux only"):
                self.assertNotIn(bad, low, (p, bad))


class Generator(unittest.TestCase):
    def test_refuses_foreign_non_empty_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "keep.txt").write_text("mine", encoding="utf-8")
            with self.assertRaises(titan_site.SiteError):
                titan_site.build(Path(tmp))
            self.assertTrue((Path(tmp) / "keep.txt").is_file())

    def test_check_flags_private_text_network_and_unsafe_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "assets").mkdir()
            (out / "assets" / "x.js").write_text("fetch('/a'); el.innerHTML = s;", encoding="utf-8")
            (out / "index.html").write_text(
                '<!doctype html><html lang="en"><head><title>t</title><meta name="description" content="d"></head>'
                '<body><main><h1>x</h1><p>/home/someone/repo</p><a href="javascript:alert(1)">a</a>'
                '<a href="https://example.com/">b</a><a href="missing.html">c</a><img src="a.png"></main></body></html>',
                encoding="utf-8")
            text = "\n".join(titan_site.check_site(out))
        for needle in ("private-looking", "network API", "unsafe DOM", "unsafe link", "external link", "broken link", "alt"):
            self.assertIn(needle, text)

    def test_markdown_escapes_html_and_drops_unsafe_links(self):
        md = ("# T\n\n<script>alert(1)</script> and <img src=x onerror=y>\n\n[x](javascript:alert(1)) [d](data:text/html,1)"
              " [ok](https://github.com/a)\n\n```html\n<b>raw</b>\n```\n\n| a | b |\n|---|---|\n| <i>c</i> | `<d>` |\n")
        r = site_md.render(md, lambda href: href)
        self.assertEqual(r.title, "T")
        self.assertNotIn("<script>", r.html)
        self.assertNotIn("<img", r.html)
        self.assertNotIn("<i>", r.html)
        self.assertNotIn("javascript:", r.html)
        self.assertNotIn("data:text", r.html)
        self.assertIn("&lt;b&gt;raw&lt;/b&gt;", r.html)
        self.assertIn('href="https://github.com/a"', r.html)

    def test_clean_clone_and_ci_run_the_site_check(self):
        import clean_clone
        self.assertEqual(clean_clone.STEPS["website"][0], ["tools/titan_site.py", "check"])
        self.assertIn("python tools/titan_site.py check", (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))

    def test_source_label_reads_release_source_state(self):
        rev = "a" * 40
        self.assertEqual(titan_site.source_label({"revision": rev, "state": "clean"}), "aaaaaaaaaaaa (clean)")
        self.assertEqual(titan_site.source_label({"revision": rev, "state": "uncommitted-changes"}), "aaaaaaaaaaaa (uncommitted changes)")
        self.assertEqual(titan_site.source_label({"revision": "unknown", "state": "unknown"}), "unknown (state unknown)")

    def test_stale_website_data_is_refused(self):
        real = titan_site.website_data.render
        try:
            titan_site.website_data.render = lambda: real() + " "
            with self.assertRaises(titan_site.SiteError):
                titan_site.collect()
        finally:
            titan_site.website_data.render = real


class BrowserContrastParity(unittest.TestCase):
    PAIRS = list(titan_site.CONTRAST_FIXTURES) + [
        ("#000", "#fff"), ("#fff8", "#000000"), ("#FF7A3D80", "#0E0F0C"), ("transparent", "white"), ("#123456", "#123456"),
        ("#595959", "#FFFFFF"), ("#949494", "#FFFFFF"), ("#0000ff", "#ffff00"), ("black", "#808080"), ("#7a7a7a", "#fafafa")]

    def test_browser_port_matches_contrast_py(self):
        rows = [{"fg": fg, "bg": bg, "ratio": contrast.contrast_ratio(fg, bg), **contrast.evaluate(contrast.contrast_ratio(fg, bg))}
                for fg, bg in self.PAIRS]
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "fixtures.json"
            f.write_text(json.dumps(rows), encoding="utf-8")
            res = procs.node_contrast_parity(f)
        if res is None:
            self.skipTest("node is not installed; the parity check also runs in every browser on page load")
        code, out = res
        self.assertNotEqual(code, -1, "parity check timed out")
        report = json.loads(out.strip().splitlines()[-1])
        self.assertEqual(report["mismatches"], [])
        self.assertEqual(code, 0)
        self.assertEqual(report["checked"], len(self.PAIRS))


if __name__ == "__main__":
    unittest.main()
