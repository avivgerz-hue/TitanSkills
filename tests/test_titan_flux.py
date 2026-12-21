"""Titan Flux: context planner, context regression checks and output compaction."""

from __future__ import annotations

import copy
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(SKILLS / "titan-flux" / "scripts"))

import compact_output as co  # noqa: E402
import context_plan as cp  # noqa: E402
import titan_registry as tr  # noqa: E402

REG = tr.load(tr.DEFAULT_REGISTRY)
ROUTES = json.loads((ROOT / "benchmarks" / "context" / "routes.json").read_text(encoding="utf-8"))["routes"]
AFTER = {o["id"]: o for o in json.loads((ROOT / "benchmarks" / "context" / "after-m05.json").read_text(encoding="utf-8"))}
THRESH = json.loads((ROOT / "benchmarks" / "context" / "thresholds.json").read_text(encoding="utf-8"))


def plan(spec, budget=None):
    return cp.plan(spec, REG, SKILLS, budget)


def route_spec(rid):
    return next(r for r in ROUTES if r["id"] == rid)


class ContextPlanner(unittest.TestCase):
    def test_measurement_matches_file_contents(self):
        o = plan(route_spec("balanced-feature"))
        for f in o["required"]:
            text = cp.skill_text(SKILLS / f["file"])
            self.assertEqual(f["est_tokens"], round(len(text) / 4), f["file"])
        c = o["context"]
        self.assertEqual(c["initial"]["chars"], c["discovery_L0"]["chars"] + c["activation"]["chars"])
        self.assertEqual(c["activation"]["est_tokens"], sum(f["est_tokens"] for f in o["required"]))

    def test_every_route_is_deterministic(self):
        for spec in ROUTES:
            self.assertEqual(plan(spec), plan(copy.deepcopy(spec)), spec["id"])

    def test_duplicates_removed_by_file_identity(self):
        spec = {"task": {"category": "visual-redesign", "complexity": "moderate"},
                "modes": {"design": "redesign"}, "facets": {"design": ["brand"]}}
        o = plan(spec)
        files = [f["file"] for f in o["required"] + o["deferred"]]
        self.assertEqual(len(files), len(set(files)))
        self.assertIn("titan-design/references/art-direction.md", {d["file"] for d in o["duplicates_removed"]})

    def test_profiles_change_what_loads(self):
        eco = plan({"task": {"category": "bugfix", "complexity": "small"}, "modes": {"engineering": "bugfix"}})
        bal = plan({"task": {"category": "bugfix", "complexity": "moderate"}, "modes": {"engineering": "bugfix"}})
        self.assertEqual([f["file"] for f in eco["required"]], ["titan-core/SKILL.md"])
        self.assertIn("titan-engineering/references/debugging.md", [f["file"] for f in bal["required"]])
        self.assertLess(eco["context"]["initial"]["est_tokens"], bal["context"]["initial"]["est_tokens"])

    def test_deep_references_are_deferred_at_every_profile(self):
        for cx in ("moderate", "substantial"):
            o = plan({"task": {"category": "new-app", "complexity": cx}, "modes": {"engineering": "new-app"}})
            deferred = {f["file"] for f in o["deferred"]}
            self.assertIn("titan-engineering/references/production.md", deferred, cx)
            self.assertNotIn("titan-engineering/references/production.md", {f["file"] for f in o["required"]})

    def test_facets_are_conditional_on_profile(self):
        spec = {"task": {"category": "feature", "complexity": "moderate"}, "modes": {"engineering": "feature"},
                "facets": {"engineering": ["security"]}}
        self.assertIn("titan-engineering/references/production.md", [f["file"] for f in plan(spec)["required"]])

    def test_every_required_file_has_a_reason(self):
        for spec in ROUTES:
            for f in plan(spec)["required"] + plan(spec)["deferred"]:
                self.assertTrue(f["reason"], f)

    def test_unknown_mode_facet_and_capability_rejected(self):
        base = {"task": {"category": "feature", "complexity": "moderate"}}
        for bad in ({"modes": {"engineering": "turbo"}}, {"facets": {"engineering": ["nope"]}},
                    {"modes": {"wizard": "x"}}, {"modes": ["x"]}, {"extra": 1}):
            with self.subTest(bad=bad), self.assertRaises(cp.SpecError):
                plan({**base, **bad})

    def test_broken_reference_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = cp.Plan(Path(d))
            with self.assertRaises(cp.SpecError):
                p.add(Path(d) / "missing.md", "x", "initial")
            with self.assertRaises(cp.SpecError):
                p.add(ROOT / "README.md", "outside", "initial")

    def test_unavailable_capability_reported(self):
        o = plan({"task": {"category": "feature", "complexity": "moderate", "host_capabilities": {"filesystem": "unavailable"}}})
        self.assertIn("engineering", {u["id"] for u in o["unavailable"]})

    def test_advisory_budget_warns_but_never_fails(self):
        o = plan(route_spec("apex-complete-app"), budget=1000)
        self.assertTrue(o["advisories"])
        self.assertIn("advisory", o["advisories"][0])
        self.assertEqual(plan(route_spec("eco-small-bugfix"), budget=100000)["advisories"], [])

    def test_labels_are_estimates(self):
        self.assertIn("estimate", plan(route_spec("eco-small-bugfix"))["note"])
        self.assertIn("planned", plan(route_spec("eco-small-bugfix"))["note"])

    def test_cli(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cp.main([str(ROOT / "benchmarks" / "context" / "routes.json"), "--json"]), 0)
        self.assertEqual(len(json.loads(buf.getvalue())), len(ROUTES))
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "bad.json"
            bad.write_text('{"category": "nope"}', encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(cp.main([str(bad)]), 1)
                self.assertEqual(cp.main([str(Path(d) / "missing.json")]), 2)


class ContextRegression(unittest.TestCase):
    """Stable routes may not silently grow; targets are reported, not enforced."""

    def test_recorded_measurement_is_current(self):
        for spec in ROUTES:
            now = plan(spec)["context"]["initial"]["est_tokens"]
            rec = AFTER[spec["id"]]["context"]["initial"]["est_tokens"]
            with self.subTest(route=spec["id"]):
                self.assertLessEqual(now, rec * (1 + THRESH["regression_tolerance"]),
                                     "context grew: justify it and regenerate benchmarks/context/after-m05.json")

    def test_same_routes_measured_before_and_after(self):
        before = json.loads((ROOT / "benchmarks" / "context" / "baseline-4867e75.json").read_text(encoding="utf-8"))
        self.assertEqual([o["id"] for o in before], [r["id"] for r in ROUTES])
        self.assertEqual(set(AFTER), {r["id"] for r in ROUTES})

    def test_eco_does_not_grow_over_baseline(self):
        before = {o["id"]: o for o in json.loads((ROOT / "benchmarks" / "context" / "baseline-4867e75.json").read_text(encoding="utf-8"))}
        for rid in ("eco-small-correction", "eco-small-bugfix"):
            self.assertLessEqual(AFTER[rid]["context"]["initial"]["est_tokens"],
                                 before[rid]["context"]["initial"]["est_tokens"], rid)


def run(text, *extra):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "out.txt"
        p.write_text(text, encoding="utf-8")
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = co.main([str(p), "--json", *extra])
        return code, json.loads(buf.getvalue()) if code == 0 else None


class Compaction(unittest.TestCase):
    def test_distinct_errors_and_warnings_survive(self):
        text = "".join(f"noise {i}\n" for i in range(500)) + "error: A failed\nwarning: B is old\nerror: C failed\n"
        code, r = run(text, "--max-lines", "20")
        for s in ("error: A failed", "warning: B is old", "error: C failed"):
            self.assertIn(s, r["output"])
        self.assertIn("[... ", r["output"])

    def test_metrics_are_accurate(self):
        code, r = run("x\n" * 100 + "done\n")
        self.assertEqual(r["original_chars"], 205)
        self.assertEqual(r["original_lines"], 101)
        self.assertEqual(r["compacted_chars"], len(r["output"]))
        self.assertEqual(r["compacted_lines"], len(r["output"].splitlines()))
        self.assertIn("repeated 100x", r["output"])

    def test_small_output_unchanged(self):
        code, r = run("all good\nexit code: 0\n")
        self.assertEqual(r["output"], "all good\nexit code: 0")
        self.assertIn("none", r["transformations"][0])

    def test_unknown_format_is_labelled(self):
        code, r = run("@@ 1\n@@ 2\n")
        self.assertEqual(r["format"], "none recognised")
        self.assertTrue(any("no test-summary format" in w for w in r["warnings"]))

    def test_truncation_is_reported(self):
        code, r = run("".join(f"line {i}\n" for i in range(400)), "--max-lines", "20")
        self.assertTrue(any("omitted" in t for t in r["transformations"]))
        self.assertTrue(any("unrecognised wording" in w for w in r["warnings"]))
        self.assertIn("line 399", r["output"])

    def test_important_lines_never_cut_even_over_limit(self):
        text = "".join(f"error: case {i}\n" for i in range(60))
        code, r = run(text, "--max-lines", "10")
        for i in range(60):
            self.assertIn(f"error: case {i}", r["output"])
        self.assertTrue(any("important lines alone exceed" in w for w in r["warnings"]))

    def test_failing_exit_status_is_kept(self):
        code, r = run("ok\n", "--exit-code", "3")
        self.assertEqual(r["exit_status"], "3")
        code, r = run("Process finished with exit code 1\n")
        self.assertTrue(r["exit_status"].startswith("1"))

    def test_multiline_traceback_kept_whole(self):
        tb = "Traceback (most recent call last):\n  File \"a.py\", line 1, in <module>\n    f()\n  File \"b.py\", line 9, in f\n    g()\nKeyError: 'x'\n"
        code, r = run("".join(f"step {i}\n" for i in range(300)) + tb, "--max-lines", "20")
        for line in tb.strip().splitlines():
            self.assertIn(line, r["output"])

    def test_non_english_diagnostics_kept(self):
        text = "".join(f"Zeile {i}\n" for i in range(300)) + "Fehler: kaputt\nエラー: 失敗\nОшибка: нет\n"
        code, r = run(text, "--max-lines", "20")
        for s in ("Fehler: kaputt", "エラー: 失敗", "Ошибка: нет"):
            self.assertIn(s, r["output"])

    def test_security_lines_kept(self):
        text = "".join(f"fetch {i}\n" for i in range(300)) + "found 2 vulnerabilities\nPermission denied: /etc\n"
        code, r = run(text, "--max-lines", "20")
        self.assertIn("found 2 vulnerabilities", r["output"])
        self.assertIn("Permission denied: /etc", r["output"])
        self.assertGreaterEqual(r["preserved"]["security_lines"], 2)

    def test_json_selection_and_malformed_json(self):
        code, r = run(json.dumps([{"id": 1, "blob": "x" * 500, "status": "error"}]), "--json-fields", "id")
        self.assertEqual(json.loads(r["output"]), [{"id": 1, "status": "error"}])
        code, r = run('{"id": 1, "status": "err', "--json-fields", "id")
        self.assertEqual(r["status"], "fallback_text")
        self.assertIn('"status": "err', r["output"])

    def test_binary_and_usage_errors(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "b.bin"
            p.write_bytes(b"\x00\x01\x02")
            self.assertEqual(co.main([str(p)]), 1)
            self.assertEqual(co.main([str(p), "--max-lines", "2"]), 2)
            self.assertEqual(co.main([str(Path(d) / "missing")]), 2)

    def test_test_totals_extracted(self):
        _, r = run("Ran 12 tests in 0.1s\n\nFAILED (failures=2, skipped=1)\n")
        self.assertEqual(r["tests"], {"ran": 12, "result": "FAILED", "failures": 2, "skipped": 1})
        _, r = run("===== 3 failed, 10 passed, 2 skipped in 1.2s =====\n")
        self.assertEqual(r["format"], "pytest")
        self.assertEqual((r["tests"]["failed"], r["tests"]["passed"], r["tests"]["skipped"]), (3, 10, 2))

    def test_never_runs_the_input(self):
        marker = Path(tempfile.gettempdir()) / "groktitan_should_not_exist"
        code, r = run(f"touch {marker}\n$(touch {marker})\n")
        self.assertFalse(marker.exists())

    def test_stdin(self):
        proc = subprocess.run([sys.executable, "-I", str(SKILLS / "titan-flux" / "scripts" / "compact_output.py"), "-"],
                              input="error: x\n", capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, 0)
        self.assertIn("error: x", proc.stdout)
        self.assertIn("source: stdin", proc.stdout)


if __name__ == "__main__":
    unittest.main()
