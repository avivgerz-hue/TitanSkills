"""Deterministic tests for Titan Design: Core integration, selective loading,
structured knowledge, the contrast/brief/issue/token utilities, the optional
layout probe, benchmark fixtures and security properties.

These tests check software and the consistency of behavioural instructions with
data. They do not judge visual quality and do not run a live agent.
"""

from __future__ import annotations

import builtins
import copy
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DESIGN = ROOT / "skills" / "titan-design"
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(DESIGN / "scripts"))

import contrast  # noqa: E402
import design  # noqa: E402
import route  # noqa: E402
import titan_registry as tr  # noqa: E402

REG = tr.load()
PROBE = DESIGN / "scripts" / "layout_probe.mjs"
DEFECTIVE = ROOT / "benchmarks" / "fixtures" / "defective-storefront"
CLEAN = ROOT / "benchmarks" / "fixtures" / "clean-page" / "index.html"
TASKS = ROOT / "benchmarks" / "tasks"
NODE = shutil.which("node")


def quiet(fn, *args):
    with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()):
        code = fn(*args)
    return code, out.getvalue()


def skill_tables() -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """Parse the mode and facet tables of SKILL.md into short reference names."""
    text = (DESIGN / "SKILL.md").read_text(encoding="utf-8")
    modes = {m.group(1): [s.strip() for s in m.group(2).split(",")]
             for m in re.finditer(r"^\| `([a-z-]+)` \| [^|]+ \| ([^|]+) \|$", text, re.M)}
    facets = {m.group(1): [s.strip() for s in m.group(2).split(",")]
              for m in re.finditer(r"^\| ([a-z]+): [^|]+ \| ([^|]+) \|$", text, re.M)}
    return modes, facets


def short(paths: list[str]) -> list[str]:
    return [Path(p).stem for p in paths]


# ---------------------------------------------------------------- integration
class CoreIntegrationTests(unittest.TestCase):
    def test_design_capability_points_to_sibling_skill(self):
        cap = tr.capability_map(REG)["design"]
        self.assertEqual(cap["status"], "implemented")
        self.assertEqual(cap["skill"], "titan-design")
        self.assertTrue((ROOT / "skills" / cap["skill"] / "SKILL.md").is_file())

    def test_ui_task_loads_design_entry_point(self):
        r = route.route({"category": "ui-creation", "complexity": "moderate"}, REG)
        self.assertIn("titan-design/SKILL.md", r["load"])

    def test_eco_small_ui_fix_loads_only_design_entry_point(self):
        r = route.route({"category": "small-fix", "complexity": "small", "ui_affected": True}, REG)
        self.assertEqual(r["profile"], "eco")
        design_loads = [p for p in r["load"] if p.startswith("titan-design/")]
        self.assertEqual(design_loads, ["titan-design/SKILL.md"])

    def test_non_ui_tasks_do_not_load_design(self):
        for task in ({"category": "bugfix", "complexity": "small"},
                     {"category": "question"},
                     {"category": "performance", "complexity": "moderate"}):
            with self.subTest(task=task):
                r = route.route(task, REG)
                self.assertFalse(any(p.startswith("titan-design/") for p in r["load"]), r["load"])

    def test_no_browser_marks_visual_render_unsupported_with_fallback(self):
        r = route.route({"category": "visual-redesign", "complexity": "moderate",
                         "host_capabilities": {"screenshot": "unavailable"}}, REG)
        vis = next(c for c in r["checks"] if c["id"] == "visual_render")
        self.assertEqual(vis["availability"], "unsupported")
        self.assertTrue(vis.get("fallback"))
        skill = (DESIGN / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("source-level", skill.lower())

    def test_design_skill_text_routes_back_to_core_limits(self):
        """Design must not claim visual verification it did not perform."""
        text = " ".join((DESIGN / "SKILL.md").read_text(encoding="utf-8").split()).lower()
        self.assertRegex(text, r"(never|do not|don't) (claim|report)[^.]*(visual|render|screenshot)")


# ---------------------------------------------------------------- selective loading
class SelectiveLoadingTests(unittest.TestCase):
    INDEX = design.load_json("reference-index.json")

    def test_skill_tables_match_reference_index(self):
        modes, facets = skill_tables()
        self.assertEqual(set(modes), set(self.INDEX["modes"]))
        self.assertEqual(set(facets), set(self.INDEX["facets"]))
        for mode, refs in modes.items():
            with self.subTest(mode=mode):
                self.assertEqual(refs, short(self.INDEX["modes"][mode]["core"]))
        for facet, refs in facets.items():
            with self.subTest(facet=facet):
                self.assertEqual(refs, short(self.INDEX["facets"][facet]["add"]))

    def test_every_index_path_exists_and_every_reference_is_reachable(self):
        listed = set()
        for entry in [*self.INDEX["modes"].values(), *self.INDEX["facets"].values()]:
            for p in entry.get("core", []) + entry.get("deep", []) + entry.get("add", []):
                self.assertTrue((DESIGN / p).is_file(), p)
                listed.add(p)
        on_disk = {f"references/{p.name}" for p in (DESIGN / "references").glob("*.md")}
        self.assertEqual(on_disk, listed)

    def test_profiles_are_monotonic(self):
        for mode in self.INDEX["modes"]:
            eco = design.select_refs(mode, ["motion", "flows"], "eco")
            bal = design.select_refs(mode, ["motion", "flows"], "balanced")
            apex = design.select_refs(mode, ["motion", "flows"], "apex")
            with self.subTest(mode=mode):
                self.assertTrue(set(eco) <= set(bal) <= set(apex))
                self.assertEqual(eco, short_to_paths(self.INDEX["modes"][mode]["core"]))
                self.assertEqual(len(apex), len(set(apex)))

    def test_component_fix_never_loads_art_direction_or_archetypes(self):
        refs = design.select_refs("component-fix", [], "apex")
        self.assertNotIn("references/art-direction.md", refs)
        self.assertFalse(any("archetype" in r for r in refs))

    def test_component_fix_eco_is_far_smaller_than_new_surface_apex(self):
        size = lambda refs: sum(design.words(DESIGN / r) for r in refs)  # noqa: E731
        small = size(design.select_refs("component-fix", [], "eco"))
        large = size(design.select_refs("new-surface", ["motion", "imagery", "flows"], "apex"))
        self.assertLess(small * 3, large)

    def test_unknown_mode_facet_or_profile_is_rejected(self):
        for args in (("nope", [], "eco"), ("critique", ["nope"], "eco"), ("critique", [], "turbo")):
            with self.subTest(args=args), self.assertRaises(design.InputError):
                design.select_refs(*args)

    def test_entry_point_and_references_stay_lean(self):
        body = (DESIGN / "SKILL.md").read_text(encoding="utf-8").split("---", 2)[2]
        self.assertLessEqual(len(body.split()), 2000)
        for p in (DESIGN / "references").glob("*.md"):
            with self.subTest(ref=p.name):
                self.assertLessEqual(len(p.read_text(encoding="utf-8").split()), 1200)


def short_to_paths(paths: list[str]) -> list[str]:
    return list(dict.fromkeys(paths))


# ---------------------------------------------------------------- knowledge data
class KnowledgeDataTests(unittest.TestCase):
    def test_shipped_data_validates(self):
        self.assertEqual(design.validate_data(), [])

    def test_minimum_counts_and_complete_fields(self):
        arch = design.load_json("archetypes.json")["archetypes"]
        anti = design.load_json("anti-patterns.json")["entries"]
        self.assertGreaterEqual(len(arch), 12)
        self.assertGreaterEqual(len(anti), 25)
        for a in arch:
            self.assertTrue(all(a.get(f) for f in design.ARCHETYPE_FIELDS), a["id"])
        for a in anti:
            self.assertTrue(all(a.get(f) for f in design.ANTIPATTERN_FIELDS), a["id"])

    def test_anti_patterns_are_contextual_not_bans(self):
        """Every anti-pattern states when the pattern is appropriate, or says never."""
        for a in design.load_json("anti-patterns.json")["entries"]:
            with self.subTest(id=a["id"]):
                when = a["appropriate_when"].strip()
                # Either an explicit "Never." (dark patterns, unlabeled controls) or a real condition.
                self.assertTrue(when.startswith("Never") or len(when.split()) >= 4, when)
                self.assertTrue(a["alternatives"])

    def test_archetypes_are_distinct(self):
        arch = design.load_json("archetypes.json")["archetypes"]
        self.assertEqual(len({a["id"] for a in arch}), len(arch))
        self.assertGreaterEqual(len({a["typography"] for a in arch}), len(arch) - 1)
        self.assertEqual({a["density"] for a in arch} & set(design.DENSITIES), set(design.DENSITIES))

    def test_archetype_lookup_by_product(self):
        code, out = quiet(design.main, ["archetypes", "--product", "ecommerce", "--json"])
        self.assertEqual(code, 0)
        self.assertIn("photo-commerce", [a["id"] for a in json.loads(out)])


class DataMutationTests(unittest.TestCase):
    """Run validate_data against mutated copies so the validator is shown to fail."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.copy = Path(self.tmp.name) / "titan-design"
        shutil.copytree(DESIGN, self.copy, ignore=shutil.ignore_patterns("__pycache__"))
        self.saved = (design.SKILL, design.DATA)
        design.SKILL, design.DATA = self.copy, self.copy / "data"

    def tearDown(self):
        design.SKILL, design.DATA = self.saved
        self.tmp.cleanup()

    def mutate(self, name: str, fn) -> list[str]:
        path = self.copy / "data" / name
        data = json.loads(path.read_text(encoding="utf-8"))
        fn(data)
        path.write_text(json.dumps(data), encoding="utf-8")
        return design.validate_data()

    def test_too_few_archetypes_rejected(self):
        self.assertTrue(self.mutate("archetypes.json", lambda d: d.__setitem__("archetypes", d["archetypes"][:5])))

    def test_missing_appropriate_when_rejected(self):
        self.assertTrue(self.mutate("anti-patterns.json", lambda d: d["entries"][0].pop("appropriate_when")))

    def test_bad_density_rejected(self):
        self.assertTrue(self.mutate("archetypes.json", lambda d: d["archetypes"][0].__setitem__("density", "huge")))

    def test_index_path_to_missing_file_rejected(self):
        self.assertTrue(self.mutate("reference-index.json",
                                    lambda d: d["modes"]["critique"]["core"].append("references/missing.md")))

    def test_unreachable_reference_rejected(self):
        (self.copy / "references" / "orphan.md").write_text("# Orphan\n", encoding="utf-8")
        self.assertTrue(design.validate_data())


# ---------------------------------------------------------------- contrast
class ContrastTests(unittest.TestCase):
    KNOWN = [("#000000", "#ffffff", 21.0), ("#777777", "#ffffff", 4.48), ("#767676", "#ffffff", 4.54),
             ("#595959", "#ffffff", 7.0), ("#ff0000", "#ffffff", 4.0), ("#aaaaaa", "#ffffff", 2.32),
             ("#fff", "#fff", 1.0)]

    def test_known_ratios(self):
        for fg, bg, ratio in self.KNOWN:
            with self.subTest(fg=fg, bg=bg):
                self.assertAlmostEqual(contrast.contrast_ratio(fg, bg), ratio, places=2)

    def test_symmetry(self):
        self.assertAlmostEqual(contrast.contrast_ratio("#336699", "#eeeeee"),
                               contrast.contrast_ratio("#eeeeee", "#336699"))

    def test_thresholds_are_not_rounded_up(self):
        """4.48 must fail AA text even though it rounds to 4.5."""
        self.assertFalse(contrast.evaluate(contrast.contrast_ratio("#777777", "#ffffff"))["text"])
        self.assertTrue(contrast.evaluate(contrast.contrast_ratio("#767676", "#ffffff"))["text"])

    def test_alpha_is_composited_over_background(self):
        self.assertAlmostEqual(contrast.contrast_ratio("rgba(0,0,0,0.5)", "#ffffff"), 3.98, places=2)
        self.assertAlmostEqual(contrast.contrast_ratio("#00000080", "#ffffff"),
                               contrast.contrast_ratio("rgba(0,0,0,0.502)", "#ffffff"), places=2)

    def test_formats_parse_equivalently(self):
        a = contrast.parse_color("#f00")
        for text in ("#ff0000", "#FF0000FF", "rgb(255, 0, 0)", "rgb(100%, 0%, 0%)", "rgba(255,0,0,1)"):
            with self.subTest(text=text):
                for got, want in zip(contrast.parse_color(text)[:3], a[:3]):
                    self.assertAlmostEqual(got, want, places=6)

    def test_invalid_input_exits_2(self):
        for argv in (["nope", "#fff"], ["#12", "#fff"], ["rgb(300,0,0)", "#fff"]):
            with self.subTest(argv=argv):
                self.assertEqual(quiet(contrast.main, argv)[0], 2)

    def test_cli_exit_codes(self):
        self.assertEqual(quiet(contrast.main, ["#000", "#fff"])[0], 0)
        self.assertEqual(quiet(contrast.main, ["#aaaaaa", "#ffffff"])[0], 1)

    def test_token_pairs(self):
        spec = {"colors": {"ink": "#1a1a1a", "paper": "#ffffff", "muted": "#8a8a8a", "line": "#d0d0d0"},
                "pairs": [["ink", "paper"], ["muted", "paper", "text"], ["muted", "paper", "large-text"],
                          ["line", "paper", "ui"]]}
        res = contrast.check_pairs(spec)
        self.assertEqual([r["pass"] for r in res], [True, False, True, False])
        with self.assertRaises(contrast.ColorError):
            contrast.check_pairs({"colors": {}, "pairs": [["a", "b"]]})
        with self.assertRaises(contrast.ColorError):
            contrast.check_pairs({**spec, "pairs": [["ink", "paper", "decorative"]]})

    def test_fixture_contrast_matches_expected(self):
        exp = json.loads((DEFECTIVE / "expected.json").read_text(encoding="utf-8"))["contrast"]
        ratio = contrast.contrast_ratio(exp["fg"], exp["bg"])
        self.assertAlmostEqual(ratio, exp["ratio"], places=2)
        self.assertEqual(contrast.evaluate(ratio)["text"], exp["text_pass"])


# ---------------------------------------------------------------- brief and issues
GOOD_BRIEF = """\
Product purpose: Online shop for a two-person ceramics studio selling small batches.
Primary audience: Gift buyers aged 30-60 who browse on phones.
Key journey: Browse collection, open a piece, add to basket.
Visual thesis: Warm unglazed-clay background, condensed serif headings set like museum labels, one oversized product photo per row with generous margins and hairline rules between pieces.
Archetype: luxury-editorial
Typography: editorial-serif headings, system sans body at 17px
Layout strategy: Single-column catalogue on phones, two columns from 1024px, 12-column grid at 1440px.
Color strategy: Clay neutral surfaces, ink text, a single glaze-blue accent for actions.
Accessibility: WCAG 2.2 AA, visible focus, 24px minimum targets.
Acceptance criteria: No horizontal overflow at 360, 390, 768, 1024 and 1440px; all text pairs pass contrast; keyboard reaches the basket.
"""


class BriefTests(unittest.TestCase):
    def test_concrete_brief_passes(self):
        self.assertEqual(design.check_brief(GOOD_BRIEF), [])

    def test_generic_thesis_is_flagged(self):
        brief = GOOD_BRIEF.replace(GOOD_BRIEF.splitlines()[3],
                                   "Visual thesis: A modern, clean, premium and elegant look.")
        self.assertTrue(any("generic" in f for f in design.check_brief(brief)))

    def test_missing_fields_are_reported(self):
        findings = design.check_brief("Visual thesis: modern and clean\n")
        self.assertTrue(any("missing field: product purpose" in f for f in findings))
        self.assertTrue(any("missing field: accessibility" in f for f in findings))

    def test_unobservable_acceptance_criteria_flagged(self):
        brief = GOOD_BRIEF.replace(GOOD_BRIEF.splitlines()[-1], "Acceptance criteria: It should feel great.")
        self.assertTrue(any("observable" in f for f in design.check_brief(brief)))


def issue(**over) -> dict:
    base = {"id": "I1", "location": "Header nav at 390px",
            "observation": "The cart button has no accessible name; screen readers announce only 'button'.",
            "evidence": "layout_probe unnamedControls: button.cart", "evidence_type": "measured",
            "impact": "Screen-reader users cannot find the cart.", "severity": "blocking",
            "correction": "Add aria-label='Cart, 2 items' to the button.",
            "verification": "Re-run the probe; unnamedControls is empty."}
    base.update(over)
    return base


class IssueTests(unittest.TestCase):
    def test_well_formed_issue_passes(self):
        self.assertEqual(design.check_issues([issue()]), [])
        self.assertEqual(design.check_issues({"issues": [issue()]}), [])

    def test_blocking_requires_non_judgment_evidence(self):
        errs = design.check_issues([issue(evidence_type="judgment")])
        self.assertTrue(any("blocking" in e for e in errs))

    def test_measured_defect_cannot_be_preference(self):
        self.assertTrue(design.check_issues([issue(severity="preference")]))

    def test_vague_observation_rejected(self):
        errs = design.check_issues([issue(observation="Make it more premium and modern")])
        self.assertTrue(any("vague" in e for e in errs))

    def test_missing_fields_unknown_fields_and_duplicates(self):
        bad = issue()
        bad.pop("verification")
        errs = design.check_issues([bad, issue(score=9), issue(id="I1")])
        self.assertTrue(any("missing" in e for e in errs))
        self.assertTrue(any("unknown fields" in e for e in errs))
        self.assertTrue(any("duplicate" in e for e in errs))

    def test_non_list_rejected(self):
        self.assertTrue(design.check_issues("nope"))


# ---------------------------------------------------------------- token scan
class TokenScanTests(unittest.TestCase):
    def test_counts_raw_literals_outside_custom_properties(self):
        with tempfile.TemporaryDirectory() as d:
            css = Path(d) / "a.css"
            css.write_text(":root{--ink:#111;--gap:16px}\n/* #abcdef ignored */\n"
                           ".a{color:#333;padding:13px;border:1px solid var(--ink)}\n"
                           ".b{color:#333;margin:0;background:rgba(0,0,0,.4)}\n", encoding="utf-8")
            res = design.scan_tokens([Path(d)])
        self.assertEqual(res["token_definitions"], 2)
        self.assertEqual(res["raw_colors"], {"#333": 2, "rgba(0,0,0,.4)": 1})
        self.assertEqual(res["raw_px_values"], {"13px": 1})


# ---------------------------------------------------------------- layout probe
def run_probe(*args: str) -> tuple[int, dict | None, str]:
    proc = subprocess.run([NODE, str(PROBE), *args], capture_output=True, text=True, timeout=120,
                          env={**os.environ})
    try:
        data = json.loads(proc.stdout) if proc.stdout.strip() else None
    except json.JSONDecodeError:
        data = None
    return proc.returncode, data, proc.stderr


@unittest.skipUnless(NODE, "node not installed; the probe is optional")
class LayoutProbeTests(unittest.TestCase):
    def setUp(self):
        code, data, _ = run_probe(str(CLEAN), "--viewports", "390x844")
        if code == 3:
            self.skipTest("Playwright unavailable; the probe degrades to status 'unavailable'")
        self.clean = (code, data)

    def test_degrades_to_unavailable_without_playwright(self):
        with tempfile.TemporaryDirectory() as d:
            probe = Path(d) / "layout_probe.mjs"  # isolated copy: no node_modules nearby
            shutil.copy(PROBE, probe)
            env = {k: v for k, v in os.environ.items() if k != "NODE_PATH"}
            proc = subprocess.run([NODE, str(probe), str(CLEAN)], capture_output=True, text=True,
                                  timeout=60, env=env, cwd=d)
        if proc.returncode != 3:
            self.skipTest("Playwright resolvable without NODE_PATH; cannot simulate its absence")
        self.assertEqual(json.loads(proc.stdout)["status"], "unavailable")

    def test_refuses_non_local_urls(self):
        for url in ("https://example.com", "http://192.168.1.10/", "ftp://localhost/x", "http://localhost.evil.test/"):
            with self.subTest(url=url):
                code, _, err = run_probe(url)
                self.assertEqual(code, 2)
                self.assertRegex(err, r"refusing|unsupported scheme")

    def test_clean_page_reports_nothing(self):
        code, data = self.clean
        self.assertEqual(code, 0)
        r = data["results"][0]
        for key in ("overflowingElements", "brokenImages", "imagesMissingAlt", "unnamedControls",
                    "smallTextCandidates", "consoleErrors", "blockedExternalRequests"):
            self.assertEqual(r[key], [], key)

    def test_defective_fixture_matches_expected_findings(self):
        exp = json.loads((DEFECTIVE / "expected.json").read_text(encoding="utf-8"))["viewport_390"]
        code, data, _ = run_probe(str(DEFECTIVE / "index.html"), "--viewports", "390x844")
        self.assertEqual(code, 1)
        r = data["results"][0]
        els = lambda key: [i["element"] for i in r[key]]  # noqa: E731
        self.assertGreaterEqual(r["pageOverflowX"], exp["pageOverflowX_min"])
        self.assertIn(exp["overflowing_contains"], els("overflowingElements"))
        self.assertNotIn(exp["must_not_overflow"], els("overflowingElements"))
        self.assertTrue(any(exp["brokenImages_contains"] in i["src"] for i in r["brokenImages"]))
        self.assertGreaterEqual(len(r["imagesMissingAlt"]), exp["imagesMissingAlt_min"])
        for el in exp["unnamedControls_contains"]:
            self.assertIn(el, els("unnamedControls"))
        self.assertIn(exp["smallTargetCandidates_contains"], els("smallTargetCandidates"))
        self.assertIn(exp["smallTextCandidates_contains"], els("smallTextCandidates"))
        self.assertGreaterEqual(len(r["consoleErrors"]), exp["consoleErrors_min"])
        self.assertTrue(any(exp["blockedExternalRequests_contains"] in u for u in r["blockedExternalRequests"]))

    def test_redesign_baseline_passes_functional_acceptance(self):
        check = TASKS / "design-f-redesign-preserve" / "acceptance" / "check_function.mjs"
        page = TASKS / "design-f-redesign-preserve" / "fixture" / "index.html"
        proc = subprocess.run([NODE, str(check), str(page)], capture_output=True, text=True, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(proc.stdout.count("PASS"), 9)


class ProbeStaticTests(unittest.TestCase):
    """Properties of the probe source that hold without running it."""
    SRC = PROBE.read_text(encoding="utf-8")

    def test_probe_blocks_external_requests_and_writes_nothing(self):
        self.assertIn("route(", self.SRC)
        self.assertIn("abort", self.SRC)
        self.assertNotRegex(self.SRC, r"writeFile|createWriteStream|screenshot\(|child_process|fetch\(")

    def test_probe_degrades_when_playwright_missing(self):
        self.assertIn('"unavailable"', self.SRC)
        self.assertRegex(self.SRC, r"process\.exit\(3\)")


# ---------------------------------------------------------------- benchmarks
class BenchmarkFixtureTests(unittest.TestCase):
    def test_design_tasks_have_prompt_and_rubric(self):
        tasks = sorted(p for p in TASKS.glob("design-*") if p.is_dir())
        self.assertEqual([t.name[len("design-")] for t in tasks], list("abcdefghij"))  # M03 a-f, M07 g-i, M10 j
        for t in tasks:
            with self.subTest(task=t.name):
                self.assertTrue((t / "task.md").is_file())
                readme = (t / "README.md").read_text(encoding="utf-8").lower()
                for section in ("functional", "responsive", "accessibility", "rubric"):
                    self.assertIn(section, readme)

    def test_task_prompts_do_not_mention_groktitan(self):
        """The prompt is identical for stock and GrokTitan runs, so it must not name the skill."""
        for t in TASKS.glob("design-*/task.md"):
            with self.subTest(task=t.parent.name):
                self.assertNotRegex(t.read_text(encoding="utf-8").lower(), r"titan-core|titan|skill")

    def test_fixtures_are_labelled_synthetic_and_offline(self):
        task_files = [f for f in TASKS.glob("design-*/fixture/**/*") if f.is_file()]
        for p in [*DEFECTIVE.glob("*.html"), CLEAN, *task_files]:
            with self.subTest(file=str(p.relative_to(ROOT))):
                text = p.read_text(encoding="utf-8")
                if p.suffix in (".html", ".md"):
                    self.assertRegex(text.lower(), r"synthetic")
                # Only the deliberately blocked D10 stylesheet may reference a remote host.
                allowed = {"fonts.example.invalid"} | ({"www.w3.org"} if p.suffix == ".svg" else set())  # SVG namespace
                hosts = set(re.findall(r"https?://([^/\"' )]+)", text)) - allowed
                self.assertEqual(hosts, set(), hosts)


# ---------------------------------------------------------------- security
SCRIPTS = sorted((ROOT / "skills").glob("*/scripts/*.py"))


class DesignSecurityTests(unittest.TestCase):
    def test_scripts_import_no_network_or_process_modules(self):
        banned = re.compile(r"^\s*(import|from)\s+(socket|subprocess|urllib|http|requests|ftplib|smtplib|asyncio)\b", re.M)
        self.assertTrue(SCRIPTS)
        for p in SCRIPTS:
            with self.subTest(script=p.name):
                self.assertIsNone(banned.search(p.read_text(encoding="utf-8")))

    def test_scripts_run_without_network_process_or_writes(self):
        def refuse(*a, **k):
            raise AssertionError("forbidden side effect attempted")

        real_open = builtins.open

        def guarded_open(file, mode="r", *a, **k):
            if any(m in mode for m in "wax+"):
                raise AssertionError(f"write attempted: {file}")
            return real_open(file, mode, *a, **k)

        with tempfile.TemporaryDirectory() as d:
            brief = Path(d) / "b.md"
            brief.write_text(GOOD_BRIEF, encoding="utf-8")
            issues = Path(d) / "i.json"
            issues.write_text(json.dumps([issue()]), encoding="utf-8")
            saved = (socket.socket, socket.create_connection, subprocess.Popen, builtins.open,
                     Path.write_text, Path.write_bytes)
            socket.socket = socket.create_connection = subprocess.Popen = refuse
            builtins.open = guarded_open
            Path.write_text = Path.write_bytes = refuse
            try:
                calls = [(contrast.main, ["#000", "#fff"]), (design.main, ["check-data"]),
                         (design.main, ["refs", "--mode", "new-surface", "--profile", "apex"]),
                         (design.main, ["archetypes"]), (design.main, ["typography"]),
                         (design.main, ["antipatterns", "--category", "layout"]),
                         (design.main, ["brief", str(brief)]), (design.main, ["issues", str(issues)]),
                         (design.main, ["tokens", str(DEFECTIVE)])]
                for fn, argv in calls:
                    with self.subTest(argv=argv):
                        self.assertIn(quiet(fn, argv)[0], (0, 1))
            finally:
                (socket.socket, socket.create_connection, subprocess.Popen, builtins.open,
                 Path.write_text, Path.write_bytes) = saved

    def test_design_skill_text_has_no_urls_or_control_bypass(self):
        bad = re.compile(r"(bypass|disable|circumvent|skip)\s+(the\s+)?(permission|approval|sandbox|safety|security check)", re.I)
        files = [DESIGN / "SKILL.md", *sorted((DESIGN / "references").glob("*.md")), *sorted((DESIGN / "data").glob("*.json"))]
        for p in files:
            text = p.read_text(encoding="utf-8")
            with self.subTest(file=p.name):
                self.assertNotRegex(text, r"https?://", "skill text must not point agents at URLs to fetch")
                for m in bad.finditer(text):
                    self.assertRegex(text[max(0, m.start() - 40): m.start()].lower(), r"\b(never|not|don't|no)\b")

    def test_skill_forbids_invented_image_urls_and_fake_testimonials(self):
        text = " ".join(p.read_text(encoding="utf-8") for p in [DESIGN / "SKILL.md", *(DESIGN / "references").glob("*.md")])
        text = " ".join(text.split()).lower()
        self.assertRegex(text, r"(never|do not|don't) invent[^.]*(image )?url")
        self.assertRegex(text, r"(testimonial|metric)")


if __name__ == "__main__":
    unittest.main()
