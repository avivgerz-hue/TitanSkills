"""Titan Shield (Milestone 11): regression tests for defects found in the security and reliability audit.

Every test here corresponds to a behaviour that was observed to be wrong (or to a documented boundary that must stay
true) in docs/security-audit.md. Fixtures are harmless synthetic files in temporary directories; candidate code is never
run except the trusted reference copies of this repository's own benchmarks. Timing is never asserted.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))  # noqa: E702
from symlink_support import skip_without_symlinks  # noqa: E402
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
for sub in ("tools", "benchmarks", "benchmarks/harness"):
    sys.path.insert(0, str(ROOT / sub))

import clean_clone  # noqa: E402
import connect_lib as cl  # noqa: E402
import controls  # noqa: E402
import evidence  # noqa: E402
import importer  # noqa: E402
import install  # noqa: E402
import integrity  # noqa: E402
import package  # noqa: E402
import procs  # noqa: E402
import run_acceptance  # noqa: E402


def cli(fn, argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = fn(argv)
    return rc, out.getvalue(), err.getvalue()


class InstallerHardening(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.base = Path(self._t.name)
        self.dest = self.base / "proj" / ".agents" / "skills"
        self.args = ["--dest", str(self.dest), "--skills", "titan-core"]
        rc, _, err = cli(install.main, ["install", *self.args, "--apply"])
        self.assertEqual(rc, 0, err)

    def tearDown(self):
        self._t.cleanup()

    def manifest(self) -> dict:
        return json.loads((self.dest / cl.MANIFEST_NAME).read_text(encoding="utf-8"))

    @skip_without_symlinks

    def test_a_planted_temporary_link_is_not_followed(self):
        outside = self.base / "outside.txt"
        outside.write_text("ORIGINAL", encoding="utf-8")
        (self.dest / (cl.JOURNAL_NAME + ".groktitan-tmp")).symlink_to(outside)
        (self.dest / "titan-core" / "SKILL.md").write_text("changed locally", encoding="utf-8")
        rc, _, err = cli(install.main, ["install", *self.args, "--apply", "--on-conflict", "overwrite"])
        self.assertEqual(outside.read_text(encoding="utf-8"), "ORIGINAL", "a write went through a planted link")

    def test_manifest_fields_of_the_wrong_type_give_a_clear_error_not_a_traceback(self):
        doc = self.manifest()
        for label, patch in (("version", {"version": 5}), ("skills", {"skills": 5}), ("skill names", {"skills": [1]}),
                             ("null version", {"version": None})):
            (self.dest / cl.MANIFEST_NAME).write_text(json.dumps({**doc, **patch}), encoding="utf-8")
            for cmd in ("verify", "plan", "uninstall"):
                with self.subTest(field=label, command=cmd):
                    rc, _, err = cli(install.main, [cmd, "--dest", str(self.dest)])
                    self.assertEqual(rc, 1)
                    self.assertIn("wrong type", err)

    @skip_without_symlinks

    def test_a_symlinked_journal_is_refused(self):
        real = self.base / "j.json"
        real.write_text("{}", encoding="utf-8")
        (self.dest / cl.JOURNAL_NAME).symlink_to(real)
        rc, _, err = cli(install.main, ["verify", "--dest", str(self.dest)])
        self.assertNotEqual(rc, 0)

    def test_a_file_changed_between_plan_and_apply_is_not_overwritten(self):
        target = self.dest / "titan-core" / "SKILL.md"
        manifest = install.load_manifest(self.dest)
        source, version, names, _ = install.load_source(None, ["titan-core"], False)
        # make the managed file differ from the package so the plan says "replace"
        doc = dict(manifest, files={**manifest["files"], "titan-core/SKILL.md": cl.sha256_bytes(target.read_bytes())})
        stale = target.read_bytes()
        target.write_bytes(stale + b"\n<!-- old -->")
        doc["files"]["titan-core/SKILL.md"] = cl.sha256_bytes(target.read_bytes())
        plan = install.plan_install("update", self.dest, source, version, names, doc, None, "abort", "custom")
        self.assertEqual([i.op for i in plan.items if i.rel == "titan-core/SKILL.md"], ["replace"])
        target.write_bytes(b"the user edited this after the plan")                    # the race
        with self.assertRaises(cl.ConnectError):
            install.apply_install(plan, source, doc, "abort")
        self.assertEqual(target.read_bytes(), b"the user edited this after the plan")

    def test_uninstall_keeps_a_file_edited_after_the_plan_and_says_so(self):
        manifest = install.load_manifest(self.dest)
        plan = install.plan_uninstall(self.dest, manifest, False, "custom")
        target = self.dest / "titan-core" / "SKILL.md"
        target.write_text("edited after the plan", encoding="utf-8")
        left = install.apply_uninstall(plan, manifest)
        self.assertIn("titan-core/SKILL.md", left)
        self.assertEqual(target.read_text(encoding="utf-8"), "edited after the plan")
        self.assertIn("titan-core/SKILL.md", self.manifest()["files"])

    def test_an_interrupted_uninstall_leaves_a_truthful_manifest_and_can_be_resumed(self):
        manifest = install.load_manifest(self.dest)
        plan = install.plan_uninstall(self.dest, manifest, False, "custom")
        victims = [i for i in plan.items if i.op == "remove"]
        fail_on = self.dest / victims[len(victims) // 2].rel
        real_unlink = Path.unlink

        def flaky(self_, *a, **k):
            if self_ == fail_on:
                raise PermissionError("injected failure")
            return real_unlink(self_, *a, **k)

        with mock.patch.object(Path, "unlink", flaky):
            with self.assertRaises(cl.ConnectError) as cm:
                install.apply_uninstall(plan, manifest)
        self.assertIn("re-run", str(cm.exception))
        left = self.manifest()["files"]
        self.assertIn(fail_on.relative_to(self.dest).as_posix(), left)
        for rel in left:                                       # nothing listed as managed is missing
            self.assertTrue((self.dest / rel).is_file(), rel)
        rc, _, err = cli(install.main, ["uninstall", "--dest", str(self.dest), "--apply"])
        self.assertEqual(rc, 0, err)
        self.assertFalse((self.dest / cl.MANIFEST_NAME).exists())

    @skip_without_symlinks

    def test_unrelated_files_and_links_survive_an_install_update_uninstall_cycle(self):
        keep = self.dest / "my-own-skill" / "SKILL.md"
        keep.parent.mkdir()
        keep.write_text("mine", encoding="utf-8")
        link = self.dest / "link-to-elsewhere"
        elsewhere = self.base / "elsewhere"
        elsewhere.mkdir()
        (elsewhere / "f.txt").write_text("x", encoding="utf-8")
        link.symlink_to(elsewhere)
        for argv in (["update", *self.args, "--apply"], ["uninstall", "--dest", str(self.dest), "--apply"]):
            rc, _, err = cli(install.main, argv)
            self.assertEqual(rc, 0, err)
        self.assertEqual(keep.read_text(encoding="utf-8"), "mine")
        self.assertTrue(link.is_symlink())
        self.assertEqual((elsewhere / "f.txt").read_text(encoding="utf-8"), "x")

    def test_a_second_operation_is_refused_while_the_lock_file_exists(self):
        (self.dest / install.LOCK_NAME).write_text("pid 1\n", encoding="utf-8")
        before = sorted(p.name for p in self.dest.rglob("*"))
        for argv in (["update", *self.args, "--apply"], ["uninstall", "--dest", str(self.dest), "--apply"]):
            rc, _, err = cli(install.main, argv)
            self.assertEqual(rc, 1)
            self.assertIn("another TitanSkills operation", err)
        self.assertEqual(sorted(p.name for p in self.dest.rglob("*")), before)
        (self.dest / install.LOCK_NAME).unlink()
        rc, _, err = cli(install.main, ["update", *self.args, "--apply"])
        self.assertEqual(rc, 0, err)
        self.assertFalse((self.dest / install.LOCK_NAME).exists(), "the lock must be released")

    def test_the_lock_is_released_after_a_failed_operation(self):
        (self.dest / "titan-core" / "SKILL.md").write_text("edited", encoding="utf-8")
        rc, _, _ = cli(install.main, ["update", *self.args, "--apply"])        # conflict -> exit 3, nothing applied
        self.assertEqual(rc, 3)
        self.assertFalse((self.dest / install.LOCK_NAME).exists())

    def test_unsafe_manifest_paths_are_rejected(self):
        doc = self.manifest()
        for bad in ("../escape", "/abs", "a/../b", "C:evil", "a\\b", ""):
            (self.dest / cl.MANIFEST_NAME).write_text(json.dumps({**doc, "files": {bad: "0" * 64}}), encoding="utf-8")
            with self.subTest(path=bad):
                rc, _, err = cli(install.main, ["uninstall", "--dest", str(self.dest), "--apply"])
                self.assertEqual(rc, 1)
                self.assertIn("unsafe", err)


class PackageInventoryHardening(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._t = tempfile.TemporaryDirectory()
        cls.out = Path(cls._t.name) / "skills"
        cli(package.main, ["build", "skills", "--out", str(cls.out)])

    @classmethod
    def tearDownClass(cls):
        cls._t.cleanup()

    def validate(self, mutate):
        d = Path(self._t.name) / "v"
        shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(self.out, d)
        doc = json.loads((d / cl.INVENTORY_NAME).read_text(encoding="utf-8"))
        mutate(doc)
        (d / cl.INVENTORY_NAME).write_text(json.dumps(doc), encoding="utf-8")
        return package.validate_package(d)[0]

    def test_a_valid_package_has_no_errors(self):
        self.assertEqual(package.validate_package(self.out)[0], [])

    def test_duplicate_inventory_entries_are_reported(self):
        errs = self.validate(lambda d: d["files"].append(dict(d["files"][0])))
        self.assertTrue(any("duplicate inventory entry" in e for e in errs), errs)

    def test_malformed_checksums_and_field_types_are_reported(self):
        self.assertTrue(any("malformed checksum" in e for e in self.validate(lambda d: d["files"][0].update(sha256=5))))
        self.assertTrue(any("malformed checksum" in e for e in self.validate(lambda d: d["files"][0].update(sha256="xyz"))))
        self.assertTrue(any("must be strings" in e for e in self.validate(lambda d: d.update(version=3))))
        self.assertTrue(any("must be strings" in e for e in self.validate(lambda d: d.update(distribution=["x"]))))

    def test_a_non_object_inventory_is_rejected_without_a_traceback(self):
        d = Path(self._t.name) / "v2"
        shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(self.out, d)
        (d / cl.INVENTORY_NAME).write_text("[]", encoding="utf-8")
        self.assertTrue(package.validate_package(d)[0])


class AcceptanceRunnerBoundary(unittest.TestCase):
    TASK = "eng-b-bugfix-billing"

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.base = Path(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def test_the_tasks_own_reference_runs_without_any_flag(self):
        wd = self.base / "ref"
        shutil.copytree(ROOT / "benchmarks" / "tasks" / self.TASK / "reference", wd)
        rc, out, _ = cli(run_acceptance.main, [self.TASK, str(wd), "--json"])
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out)["mode"], "trusted-fixture")

    def test_any_other_work_directory_is_refused_and_nothing_runs(self):
        wd = self.base / "cand"
        shutil.copytree(ROOT / "benchmarks" / "tasks" / self.TASK / "fixture", wd)
        marker = self.base / "ran.txt"
        (wd / "billing.py").write_text(f"open({str(marker)!r}, 'w').write('executed')\n", encoding="utf-8")
        rc, _, err = cli(run_acceptance.main, [self.TASK, str(wd)])
        self.assertEqual(rc, 2)
        self.assertIn("candidate code of unknown origin", err)
        self.assertIn("cannot verify isolation", err)
        self.assertFalse(marker.exists(), "candidate code was executed without acknowledgement")

    def test_acknowledged_candidate_runs_are_labelled_isolation_unverified(self):
        wd = self.base / "cand"
        shutil.copytree(ROOT / "benchmarks" / "tasks" / self.TASK / "fixture", wd)
        (wd / "NOTES.md").write_text("a candidate added a file", encoding="utf-8")
        rc, out, _ = cli(run_acceptance.main, [self.TASK, str(wd), "--candidate-code-acknowledged", "--json"])
        res = json.loads(out)
        self.assertEqual((res["mode"], res["isolation"]), ("candidate", "unverified"))
        self.assertIn(rc, (0, 1))

    @skip_without_symlinks

    def test_a_symlink_makes_a_tree_unequal_to_the_fixture(self):
        wd = self.base / "cand"
        shutil.copytree(ROOT / "benchmarks" / "tasks" / self.TASK / "fixture", wd)
        (wd / "link").symlink_to(self.base)
        self.assertEqual(run_acceptance.workdir_mode(self.TASK, wd), "candidate")

    def test_the_child_environment_carries_no_inherited_secrets(self):
        with mock.patch.dict(os.environ, {"TITAN_TEST_SECRET": "synthetic-not-a-secret", "PATH": os.environ["PATH"]}):
            o = procs.run_fixed([sys.executable, "-c", "import os;print('TITAN_TEST_SECRET' in os.environ)"], ROOT, 30)
        self.assertEqual((o.status, o.stdout.strip()), ("ok", "False"))

    @unittest.skipUnless(os.name == "posix", "process groups are POSIX only")
    def test_a_timeout_fails_the_run_and_stops_descendants(self):
        tasks = self.base / "tasks"
        acc = tasks / "eng-probe" / "acceptance"
        acc.mkdir(parents=True)
        pidfile = self.base / "child.pid"
        (acc / "test_hang.py").write_text(
            "import os, subprocess, sys, time, unittest\n"
            "class T(unittest.TestCase):\n"
            "    def test_hang(self):\n"
            f"        p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
            f"        open({str(pidfile)!r}, 'w').write(str(p.pid))\n"
            "        time.sleep(60)\n", encoding="utf-8")
        with mock.patch.object(run_acceptance, "TASKS", tasks), mock.patch.object(run_acceptance, "TIMEOUT_S", 3):
            res = run_acceptance.run("eng-probe", self.base)
        self.assertEqual(res["result"], "failed")
        self.assertIn("timeout", res["reason"])
        self.assertTrue(res["partial_output"])
        pid = int(pidfile.read_text(encoding="utf-8"))
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and self._alive(pid):
            time.sleep(0.2)
        self.assertFalse(self._alive(pid), "a descendant of the timed-out suite is still running")

    @staticmethod
    def _alive(pid: int) -> bool:
        """Running, not merely a zombie waiting for a parent that never reaps it (common in containers)."""
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        try:
            state = Path(f"/proc/{pid}/status").read_text(encoding="utf-8").split("State:")[1].split()[0]
        except (OSError, IndexError):
            return True
        return state != "Z"

    def test_noisy_output_is_bounded_and_labelled(self):
        tasks = self.base / "tasks"
        acc = tasks / "eng-probe" / "acceptance"
        acc.mkdir(parents=True)
        (acc / "test_noise.py").write_text(
            "import sys, unittest\nclass T(unittest.TestCase):\n    def test_noise(self):\n"
            "        sys.stderr.write('x' * 300000)\n", encoding="utf-8")
        with mock.patch.object(run_acceptance, "TASKS", tasks), mock.patch.object(run_acceptance, "MAX_CAPTURE", 1000):
            res = run_acceptance.run("eng-probe", self.base)
        self.assertTrue(res.get("output_truncated"))
        self.assertEqual(res["ran"], 1)               # the summary at the end of the stream still parsed


class ProcessLauncher(unittest.TestCase):
    def test_outcomes_are_explicit_and_exit_status_is_kept(self):
        py = sys.executable
        self.assertEqual(procs.run_fixed([py, "-c", "pass"], ROOT, 30).status, "ok")
        o = procs.run_fixed([py, "-c", "import sys; sys.exit(7)"], ROOT, 30)
        self.assertEqual((o.status, o.returncode, o.ok), ("nonzero", 7, False))
        self.assertEqual(procs.run_fixed(["no-such-program-titan"], ROOT, 30).status, "missing")
        self.assertEqual(procs.run_fixed([py, "-c", "pass"], ROOT / "does-not-exist", 30).status, "error")

    def test_a_timeout_is_never_success_and_keeps_partial_output(self):
        o = procs.run_fixed([sys.executable, "-c", "import time,sys; print('partial', flush=True); time.sleep(30)"], ROOT, 2)
        self.assertEqual((o.status, o.ok, o.returncode), ("timeout", False, None))
        self.assertIn("partial", o.stdout)
        self.assertIn("partial", o.detail)

    def test_large_output_keeps_only_the_tail_and_says_so(self):
        with mock.patch.object(procs, "MAX_OUTPUT", 100):
            o = procs.run_fixed([sys.executable, "-c", "print('a'*5000 + 'END')"], ROOT, 30)
        self.assertTrue(o.truncated)
        self.assertTrue(o.stdout.strip().endswith("END"))
        self.assertLessEqual(len(o.stdout), 101)

    def test_git_accepts_only_read_only_queries_and_no_shell_metacharacters_matter(self):
        for bad in (("push",), ("config", "--get", "user.email"), ("rev-parse; echo hi",)):
            if bad[0] in ("push", "config"):
                with self.assertRaises(ValueError):
                    procs.git(ROOT, *bad)
        # an argument that would be dangerous in a shell is just an unknown revision here
        self.assertIsNone(procs.git(ROOT, "rev-parse", "--verify", "x; echo hi"))

    def test_a_record_cannot_choose_a_command(self):
        # The launcher's public functions take no command from callers other than fixed repository programs.
        import inspect
        for fn in (procs.git, procs.node_probe, procs.node_interaction, procs.timed_tool):
            self.assertNotIn("shell", inspect.getsource(fn))


class SecretScan(unittest.TestCase):
    CASES = {
        "xai key": "XAI_API_KEY=xai-abcdefghijklmnopqrstuvwxyz0123",
        "named environment value": 'OPENAI_API_KEY="abcdefghijklmnop12345"',
        "json web token": "t eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.abcdefghijklmnopqrstuvwxyz1",
        "authorization header": "Authorization: Basic dXNlcjpwYXNzd29yZDEyMw==",
        "session cookie": "Cookie: session=abcdef0123456789abcdef; theme=dark",
        "command line flag": "run --password hunter2hunter2",
        "url credentials": "https://user:pa55w0rdpa55@example.test/x",
        "github token": "ghp_" + "a" * 36,
        "private key": "-----BEGIN RSA PRIVATE KEY-----",
    }

    def test_each_synthetic_category_is_reported_without_echoing_the_value(self):
        for label, text in self.CASES.items():
            with self.subTest(label):
                errs, _ = importer.scan_text("a.txt", text)
                self.assertTrue(errs, f"{label} not detected")
                joined = " ".join(errs)
                for fragment in ("hunter2", "abcdefghijklmnop", "pa55w0rd", "dXNlcjpw", "eyJhbGci"):
                    self.assertNotIn(fragment, joined)

    def test_ordinary_text_is_not_flagged(self):
        for text in ("tokens used: 1234567890", "max_tokens = 4096", "password policy: see the docs", "token_count: 12345678",
                     "secret = null", "the api key is described in the README"):
            with self.subTest(text):
                self.assertEqual(importer.scan_text("a.txt", text)[0], [])

    def test_a_very_long_single_line_is_scanned_in_bounded_time(self):
        line = "x" * 1_000_000 + " token=abc12345678"
        t0 = time.monotonic()
        errs, _ = importer.scan_text("big.txt", line)
        self.assertTrue(errs)
        self.assertLess(time.monotonic() - t0, 30)         # generous: guards against quadratic backtracking, not speed

    def test_unscanned_content_is_reported_never_silently_clean(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "blob.bin").write_bytes(b"\x00\x01\x02" * 100)
            (d / "u16.txt").write_bytes(("sk-" + "a" * 30).encode("utf-16"))
            (d / "noext").write_text("sk-" + "a" * 30, encoding="utf-8")
            errs, warns = importer.scan_import(d, ["blob.bin", "u16.txt", "noext"])
            self.assertTrue(any("NOT SCANNED" in w and "blob.bin" in w for w in warns), warns)
            self.assertTrue(any("u16.txt" in e for e in errs), errs)
            self.assertTrue(any("noext" in e for e in errs), errs)


class LockSymlinks(unittest.TestCase):
    @skip_without_symlinks
    def test_adding_a_link_changes_the_tree_digest_and_fails_the_lock(self):
        with tempfile.TemporaryDirectory() as d:
            tasks = Path(d) / "tasks"
            shutil.copytree(ROOT / "benchmarks" / "tasks" / "eng-b-bugfix-billing", tasks / "eng-b-bugfix-billing")
            before = evidence.sha256_tree(tasks / "eng-b-bugfix-billing" / "fixture")
            catalog = {"benchmarks": [{"id": "eng-b-bugfix-billing", "version": "1"}]}
            lock = integrity.build_lock(catalog, tasks)
            self.assertEqual(integrity.verify_lock(catalog, lock, tasks), [])
            (tasks / "eng-b-bugfix-billing" / "acceptance" / "extra.py").symlink_to(Path(d))
            self.assertNotEqual(evidence.sha256_tree(tasks / "eng-b-bugfix-billing" / "acceptance"), lock["benchmarks"]["eng-b-bugfix-billing"]["acceptance_sha256"])
            errs = integrity.verify_lock(catalog, lock, tasks)
            self.assertTrue(any("symlink in benchmark materials" in e for e in errs), errs)
            self.assertEqual(evidence.sha256_tree(tasks / "eng-b-bugfix-billing" / "fixture"), before)

    def test_a_tree_without_links_hashes_exactly_as_the_recorded_lock(self):
        catalog = integrity.load_catalog()
        lock = json.loads(integrity.LOCK.read_text(encoding="utf-8"))
        self.assertEqual(integrity.verify_lock(catalog, lock), [])


class InteractionControl(unittest.TestCase):
    def test_definition_and_outcome(self):
        self.assertEqual(controls.definition_errors(), [])
        res = controls.run_all(only="design/dead-button-interaction")[0]
        self.assertIn(res["outcome"], (controls.DETECTED, controls.UNAVAILABLE), res)
        if res["outcome"] == controls.DETECTED:
            self.assertEqual(res["exit_codes"], {"faulty": 1, "working": 0})

    def test_the_static_dead_button_control_is_still_a_documented_blind_spot(self):
        res = controls.run_all(only="design/dead-button")[0]
        self.assertEqual(res["outcome"], controls.BLIND_SPOT)


class BotKitText(unittest.TestCase):
    def test_the_bot_kit_is_plain_text_without_scripts_or_native_tool_claims(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "bk"
            rc, _, err = cli(package.main, ["build", "bot-kit", "--out", str(out)])
            self.assertEqual(rc, 0, err)
            text = "\n".join(p.read_text(encoding="utf-8").lower() for p in out.rglob("*.md"))
            for needle in ("python3 ", ".py", "node ", "bash", "shell command", "launches a cloud agent", "installs automatically"):
                self.assertNotIn(needle, text, needle)
            self.assertFalse([p for p in out.rglob("*") if p.suffix in (".py", ".mjs", ".sh")])


class CleanClone(unittest.TestCase):
    def test_unknown_steps_are_refused(self):
        rc, _, err = cli(clean_clone.main, ["--steps", "rm-rf"])
        self.assertEqual(rc, 2)
        self.assertIn("unknown step", err)

    def test_required_files_are_not_matched_by_an_ignore_rule(self):
        """IR-21: an ignore rule hid a benchmark directory. Every required source file must be addressable by git."""
        git = shutil.which("git")
        if not git or not (ROOT / ".git").exists():
            self.skipTest("not a git checkout")
        required = [p.relative_to(ROOT).as_posix() for p in (ROOT / "benchmarks" / "tasks").glob("*/task.md")]
        required += [p.relative_to(ROOT).as_posix() for p in (ROOT / "skills").glob("*/SKILL.md")]
        self.assertGreater(len(required), 30)
        r = subprocess.run([git, "check-ignore", "--no-index", *required], cwd=ROOT, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 1, f"required files match an ignore rule: {r.stdout}")

    def test_a_fresh_local_clone_passes_the_selected_steps(self):
        git = shutil.which("git")
        if not git or not (ROOT / ".git").exists():
            self.skipTest("not a git checkout")
        rc, out, err = cli(clean_clone.main, ["--steps", "skills,registry", "--json"])
        self.assertEqual(rc, 0, err + out)
        rep = json.loads(out)
        self.assertEqual([s["status"] for s in rep["steps"]], ["ok", "ok"])
        self.assertIn("Local reproduction", rep["note"])


if __name__ == "__main__":
    unittest.main()
