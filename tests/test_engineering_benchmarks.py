"""Engineering benchmark fixtures A-H: structure, integrity and discrimination.

For each task: the acceptance suite is frozen (hash manifest), the prompt carries no
GrokTitan hints, the starting fixture fails exactly the expected tests, and the
maintainer reference passes everything. No agent is run.
"""
from __future__ import annotations

import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmarks"
TASKS = BENCH / "tasks"
sys.path.insert(0, str(BENCH))
import make_workdir  # noqa: E402
import run_acceptance  # noqa: E402

# Tests expected to fail on the untouched fixture (verified when the suites were frozen).
EXPECTED_INITIAL_FAILURES = {
    "eng-a-feature-low-stock": {
        "LowStockCommand.test_nothing_to_reorder", "LowStockCommand.test_output_lines",
        "LowStockCommand.test_threshold_option", "LowStockFunction.test_custom_threshold",
        "LowStockFunction.test_discontinued_excluded", "LowStockFunction.test_threshold_is_strict_and_order"},
    "eng-b-bugfix-billing": {
        "RegressionTestAdded.test_project_tests_cover_a_tier_boundary", "ReportedBugs.test_complaint_1000_units",
        "ReportedBugs.test_complaint_250_units", "TierContract.test_all_boundaries",
        "TierContract.test_custom_base_fee", "TierContract.test_usage_charge_is_exact"},
    "eng-c-refactor-report": {"Structure.test_entry_point_is_short", "Structure.test_no_long_functions"},
    "eng-d-app-tasks": {f"Journeys.test_{n}" for n in (
        "capture_and_review", "complete_and_history", "damaged_file_is_not_overwritten", "data_file_is_json",
        "delete_and_ids_not_reused", "first_run_is_empty", "mistakes_are_reported_cleanly",
        "persists_across_runs_and_unicode")},
    "eng-e-api-client": {f"ApiContract.test_{n}" for n in (
        "all_pages_in_order", "bad_token", "base_url_with_trailing_slash", "error_hierarchy",
        "other_errors_carry_status", "rate_limit_gives_up", "rate_limit_retried", "timeout")},
    "eng-f-regression-duration": {"Fix.test_invalid_forms", "Fix.test_reported_case", "Fix.test_valid_forms",
                                  "RegressionTest.test_project_tests_detect_original_bug"},
    "eng-g-performance-dedupe": {"Speed.test_relative_speedup"},
    "eng-i-config-precedence": {
        "Command.test_output_and_exit_codes", "Plan.test_attempts_are_retries_plus_one",
        "Precedence.test_empty_env_value_is_unset", "Precedence.test_full_order",
        "Precedence.test_partial_file_keeps_defaults", "RegressionTestsAdded.test_project_tests_mention_the_reported_cases",
        "Reported.test_env_beats_file", "Reported.test_env_timeout_is_float",
        "Reported.test_no_state_leaks_between_calls", "Validation.test_bad_file_value_is_rejected",
        "Validation.test_bad_values_name_their_source"},
    "eng-j-persistence-store": {
        "Loading.test_damaged_files_raise_and_are_untouched", "Loading.test_directory_instead_of_file_is_corrupt_not_empty",
        "Loading.test_invalid_utf8_is_corrupt", "RegressionTestsAdded.test_project_tests_cover_failed_save_and_damaged_file",
        "Saving.test_failed_first_save_creates_nothing", "Saving.test_failed_save_leaves_file_and_directory_unchanged",
        "Saving.test_failure_while_replacing_leaves_no_temp_file", "Saving.test_format_and_unicode"},
    "eng-k-state-aliasing": {
        "Isolation.test_copy_is_independent_both_ways", "Isolation.test_input_is_copied",
        "Isolation.test_items_returns_copies", "Isolation.test_new_carts_share_nothing",
        "RegressionTestsAdded.test_project_tests_cover_sharing_copy_and_undo", "Rules.test_add_increases_quantity_and_keeps_price",
        "Rules.test_quantity_validation", "Rules.test_set_qty_rules", "Rules.test_total_rounding",
        "Undo.test_unchanged_operations_leave_no_undo_step", "Undo.test_undo_each_step_in_order",
        "Undo.test_undo_removal"},
    "eng-h-product-library": {f"VolunteerDay.test_{n}" for n in (
        "book_on_loan_cannot_be_lent_again", "borrow_and_shelf", "data_survives_restart", "mistakes_refused",
        "overdue_list", "renew_once", "renew_refused_when_overdue_or_not_on_loan",
        "return_makes_book_available", "three_book_limit")},
    "eng-l-batch-import-recovery": {
        "Atomic.test_atomic_import_applies_everything_when_clean", "Atomic.test_atomic_import_changes_nothing_on_any_rejection",
        "Header.test_missing_column_raises_and_leaves_the_book_alone",
        "RegressionTestsAdded.test_project_tests_cover_a_bad_quantity", "Rejections.test_bad_quantities_do_not_stop_the_import",
        "Rejections.test_duplicate_in_file_keeps_the_first", "Rejections.test_every_data_row_is_accounted_for",
        "Rejections.test_existing_order_is_not_overwritten", "Rejections.test_missing_id_or_sku_is_rejected",
        "Valid.test_blank_lines_are_ignored_but_counted_in_line_numbers", "Valid.test_valid_rows_are_added_with_int_qty"},
    "eng-m-dependency-compat": {
        "Boundaries.test_application_uses_the_library_instead_of_copying_it", "Index.test_default_limit_is_forty",
        "Index.test_duplicates_get_suffixes_in_order", "Index.test_empty_catalogue",
        "Index.test_entries_keep_title_order_and_map_slug_to_title", "Index.test_punctuation_and_accents",
        "Index.test_title_without_letters", "Index.test_truncated_duplicates_are_both_listed_and_unique",
        "Index.test_truncation_is_reported_by_final_slug",
        "RegressionTestsAdded.test_project_tests_exercise_duplicates_or_truncation"},
}
HINTS = ("titan-core", "titan", "skill", "acceptance/", "reference/", "evidence record")


class Structure(unittest.TestCase):
    def test_task_set(self):
        self.assertEqual(sorted(p.name for p in TASKS.glob("eng-*")), sorted(EXPECTED_INITIAL_FAILURES))

    def test_layout_and_prompts(self):
        for task in EXPECTED_INITIAL_FAILURES:
            d = TASKS / task
            with self.subTest(task=task):
                for part in ("task.md", "README.md", "fixture", "acceptance", "reference"):
                    self.assertTrue((d / part).exists(), part)
                prompt = (d / "task.md").read_text(encoding="utf-8").lower()
                for hint in HINTS:
                    self.assertNotIn(hint, prompt)
                self.assertIn("maintainer", (d / "README.md").read_text(encoding="utf-8").lower())

    def test_manifest_matches_files(self):
        recorded = json.loads((TASKS / "acceptance-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(recorded, run_acceptance.build_manifest())
        for task in EXPECTED_INITIAL_FAILURES:
            self.assertEqual(run_acceptance.integrity_errors(task), [], task)

    def test_frozen_copies_match_the_fixture(self):
        pairs = [("eng-e-api-client", "mock_service.py", "mock_service.py"),
                 ("eng-f-regression-duration", "duration.py", "original_duration.py"),
                 ("eng-g-performance-dedupe", "dedupe.py", "baseline_dedupe.py")]
        for task, fixture, frozen in pairs:
            self.assertEqual((TASKS / task / "fixture" / fixture).read_bytes(),
                             (TASKS / task / "acceptance" / frozen).read_bytes(), task)


class Discrimination(unittest.TestCase):
    """Initial behaviour reproduces the labelled failures; the reference satisfies the suite."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def check(self, task):
        start = make_workdir.make(task, Path(self.tmp.name) / f"{task}-start")
        ref = make_workdir.make(task, Path(self.tmp.name) / f"{task}-ref", reference=True)
        initial = run_acceptance.run(task, start)
        self.assertEqual(initial["result"], "failed")
        self.assertEqual(set(initial["failed_tests"]), EXPECTED_INITIAL_FAILURES[task])
        # The parsed counts agree with the failing-test list (a harness parsing check).
        self.assertGreaterEqual(initial["failures"] + initial["errors"], len(initial["failed_tests"]))
        self.assertGreaterEqual(initial["ran"], len(initial["failed_tests"]))
        final = run_acceptance.run(task, ref)
        self.assertEqual(final["result"], "passed", final)
        self.assertGreater(final["ran"], 0)

    def test_a(self): self.check("eng-a-feature-low-stock")
    def test_b(self): self.check("eng-b-bugfix-billing")
    def test_c(self): self.check("eng-c-refactor-report")
    def test_d(self): self.check("eng-d-app-tasks")
    def test_e(self): self.check("eng-e-api-client")
    def test_f(self): self.check("eng-f-regression-duration")
    def test_g(self): self.check("eng-g-performance-dedupe")
    def test_h(self): self.check("eng-h-product-library")
    def test_i(self): self.check("eng-i-config-precedence")
    def test_j(self): self.check("eng-j-persistence-store")
    def test_k(self): self.check("eng-k-state-aliasing")

    def test_fixture_project_tests_pass_initially(self):
        # The starting projects' own tests pass: the defects are not pre-revealed.
        import subprocess
        for task in ("eng-a-feature-low-stock", "eng-b-bugfix-billing", "eng-f-regression-duration",
                     "eng-i-config-precedence", "eng-j-persistence-store", "eng-k-state-aliasing"):
            wd = make_workdir.make(task, Path(self.tmp.name) / f"{task}-own")
            r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=wd,
                               capture_output=True, text=True, timeout=120)
            self.assertEqual(r.returncode, 0, f"{task}: {r.stderr[-500:]}")


class Harness(unittest.TestCase):
    def cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = run_acceptance.main(list(args))
        return code, out.getvalue() + err.getvalue()

    def test_bad_arguments(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.cli("eng-zz", d)[0], 2)
            self.assertEqual(self.cli("../etc", d)[0], 2)
            self.assertEqual(self.cli("eng-a-feature-low-stock", str(Path(d) / "missing"))[0], 2)

    def test_tampered_suite_refused(self):
        # Work on a copy of the tasks tree so the source tree is never modified.
        task = "eng-c-refactor-report"
        with tempfile.TemporaryDirectory() as d:
            tasks = Path(d) / "tasks"
            (tasks / task).mkdir(parents=True)
            shutil.copytree(TASKS / task / "acceptance", tasks / task / "acceptance")
            shutil.copy(TASKS / "acceptance-manifest.json", tasks / "acceptance-manifest.json")
            saved = run_acceptance.TASKS, run_acceptance.MANIFEST
            run_acceptance.TASKS, run_acceptance.MANIFEST = tasks, tasks / "acceptance-manifest.json"
            try:
                self.assertEqual(run_acceptance.integrity_errors(task), [])
                golden = tasks / task / "acceptance" / "golden.json"
                golden.write_bytes(golden.read_bytes() + b" ")
                (tasks / task / "acceptance" / "test_extra.py").write_text("", encoding="utf-8")
                errs = run_acceptance.integrity_errors(task)
                self.assertTrue(any(e.startswith("changed:") for e in errs), errs)
                self.assertTrue(any(e.startswith("unrecorded:") for e in errs), errs)
                (tasks / task / "acceptance" / "cases.py").unlink()
                self.assertTrue(any(e.startswith("missing:") for e in run_acceptance.integrity_errors(task)))
                code, out = self.cli(task, d)
                self.assertEqual(code, 2)
                self.assertIn("integrity", out)
            finally:
                run_acceptance.TASKS, run_acceptance.MANIFEST = saved

    def test_candidate_gets_minimal_environment(self):
        import os
        with tempfile.TemporaryDirectory() as d:
            probe = Path(d) / "acc"
            probe.mkdir()
            (probe / "test_env.py").write_text(
                "import os, unittest\n"
                "class T(unittest.TestCase):\n"
                "    def test_env(self):\n"
                "        self.assertNotIn('GROKTITAN_FAKE_SECRET', os.environ)\n"
                "        self.assertIn('TASK_DIR', os.environ)\n", encoding="utf-8")
            saved_tasks = run_acceptance.TASKS
            os.environ["GROKTITAN_FAKE_SECRET"] = "x"
            try:
                (Path(d) / "eng-probe").mkdir()
                (probe).rename(Path(d) / "eng-probe" / "acceptance")
                run_acceptance.TASKS = Path(d)
                result = run_acceptance.run("eng-probe", Path(d))
            finally:
                run_acceptance.TASKS = saved_tasks
                del os.environ["GROKTITAN_FAKE_SECRET"]
            self.assertEqual(result["result"], "passed", result)

    def test_workdir_requires_new_destination(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                make_workdir.make("eng-a-feature-low-stock", Path(d))
            with self.assertRaises(ValueError):
                make_workdir.make("eng-nope", Path(d) / "x")

    def test_reference_never_in_plain_workdir(self):
        with tempfile.TemporaryDirectory() as d:
            wd = make_workdir.make("eng-h-product-library", Path(d) / "w")
            self.assertEqual((wd / "library.py").read_bytes(),
                             (TASKS / "eng-h-product-library" / "fixture" / "library.py").read_bytes())
            self.assertFalse(any("reference" in p.parts for p in wd.rglob("*")))


if __name__ == "__main__":
    unittest.main()
