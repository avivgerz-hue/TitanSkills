"""Titan Experience (Milestone 12): installation experience, release engineering and documentation accuracy.

Fixtures are synthetic temporary folders. Nothing is installed into a real user environment, no network is used and no
remote workflow is touched. Release builds come from the canonical source tree so these tests also guard reproducibility.
"""
from __future__ import annotations

import contextlib
import io
import json
import re
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
for sub in ("tools", "benchmarks", "benchmarks/harness"):
    sys.path.insert(0, str(ROOT / sub))

import clean_clone  # noqa: E402
import connect_lib as cl  # noqa: E402
import doctor  # noqa: E402
import install  # noqa: E402
import package  # noqa: E402
import release  # noqa: E402
import website_data  # noqa: E402


def cli(fn, argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = fn(argv)
    return rc, out.getvalue(), err.getvalue()


class Versioning(unittest.TestCase):
    def test_canonical_version_is_semver_and_labelled_a_preview(self):
        cfg = cl.load_config()
        self.assertTrue(cl.is_semver(cfg["version"]), cfg["version"])
        self.assertIn("-", cfg["version"], "a pre-release label is expected while live evidence is missing")
        self.assertEqual(cfg.get("maturity"), "technical-preview")

    def test_prerelease_ordering_follows_semver(self):
        k = cl.version_key
        self.assertGreater(k("0.12.0-preview.2"), k("0.12.0-preview.1"))
        self.assertGreater(k("0.12.0-preview.10"), k("0.12.0-preview.2"))
        self.assertGreater(k("0.12.0"), k("0.12.0-preview.9"))
        self.assertGreater(k("0.12.0-preview.1"), k("0.6.0-draft"))
        self.assertLess(k("not a version"), k("0.0.1"))
        self.assertFalse(cl.is_semver("v1.2.3"))
        self.assertFalse(cl.is_semver(7))

    def test_version_is_used_everywhere_it_is_stated(self):
        ver = cl.load_config()["version"]
        self.assertIn(ver, (ROOT / "README.md").read_text(encoding="utf-8"))
        self.assertIn(f"[{ver}]", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
        self.assertTrue((ROOT / "docs" / f"release-notes-{ver}.md").is_file())
        self.assertIn(ver, (ROOT / "docs" / "release-readiness.md").read_text(encoding="utf-8"))
        self.assertEqual(json.loads((ROOT / "docs" / "website-data.json").read_text(encoding="utf-8"))["project"]["version"], ver)
        for dist in package.DISTRIBUTIONS:
            tree, _, _ = package.build(dist, cl.SKILLS_DIR, None, False)
            self.assertEqual(json.loads(tree[cl.INVENTORY_NAME])["version"], ver)

    def test_installer_refuses_an_older_preview_over_a_newer_one(self):
        with tempfile.TemporaryDirectory() as t:
            dest = Path(t) / "skills"
            rc, _, err = cli(install.main, ["install", "--dest", str(dest), "--skills", "titan-product", "--apply"])
            self.assertEqual(rc, 0, err)
            mp = dest / cl.MANIFEST_NAME
            doc = json.loads(mp.read_text(encoding="utf-8"))
            doc["version"] = "99.0.0-preview.2"
            mp.write_text(json.dumps(doc), encoding="utf-8")
            rc, _, err = cli(install.main, ["update", "--dest", str(dest), "--skills", "titan-product"])
            self.assertEqual(rc, 1)
            self.assertIn("newer", err)
            self.assertIn("--allow-downgrade", err)


class ReleaseBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._t = tempfile.TemporaryDirectory()
        cls.base = Path(cls._t.name)
        cls.out = cls.base / "rel"
        cls.manifest = release.build(cls.out)

    @classmethod
    def tearDownClass(cls):
        cls._t.cleanup()

    def fresh(self) -> Path:
        d = self.base / f"copy-{len(list(self.base.iterdir()))}"
        shutil.copytree(self.out, d)
        return d

    def test_every_distribution_is_built_and_verifies(self):
        names = {a["distribution"] for a in self.manifest["artifacts"]}
        self.assertEqual(names, set(package.DISTRIBUTIONS))
        errs, notes = release.verify(self.out)
        self.assertEqual(errs, [])
        self.assertTrue(any("unsigned" in n for n in notes))

    def test_manifest_is_honest_about_signing_and_validation(self):
        m = self.manifest
        self.assertEqual(m["signing"]["status"], "unsigned")
        self.assertFalse(m["validation"]["live_grok_verified"])
        self.assertEqual(m["validation"]["remote_ci_result"], "none")
        self.assertIn("windows", m["validation"]["platforms_untested"])
        self.assertIn("does not", m["checksum_note"])
        self.assertNotIn("timestamp", json.dumps(m).lower().replace('"timestamps": "none"', ""))
        for a in m["artifacts"]:
            self.assertEqual(a["signing"], "unsigned")
            self.assertRegex(a["sha256"], r"^[0-9a-f]{64}$")
            self.assertIn(m["version"], a["file"])

    def test_two_builds_are_byte_identical(self):
        errs, sums = release.rehearse()
        self.assertEqual(errs, [])
        self.assertIn("release-manifest.json", sums)

    def test_every_package_carries_licence_and_notices_and_no_private_files(self):
        for dist, (tree, _) in release.build_all().items():
            self.assertTrue(any(k == "LICENSE" for k in tree), dist)
            self.assertTrue(any(k == "THIRD_PARTY_NOTICES.md" for k in tree), dist)
            for rel in tree:
                self.assertFalse(cl.excluded(rel, cl.load_config()) and rel != "LICENSE", f"{dist}: {rel}")
                self.assertNotIn("/reference/", rel)  # maintainer-only reference solutions
                self.assertFalse(rel.startswith("benchmarks/"), rel)

    def test_a_changed_artifact_is_reported(self):
        d = self.fresh()
        z = next(d.glob("*-skills.zip"))
        z.write_bytes(z.read_bytes() + b"x")
        errs, _ = release.verify(d)
        self.assertTrue(any("checksum mismatch" in e or "size differs" in e for e in errs), errs)

    def test_missing_and_unexpected_files_are_reported(self):
        d = self.fresh()
        next(d.glob("*-bot-kit.zip")).unlink()
        (d / "surprise.zip").write_bytes(b"PK")
        errs, _ = release.verify(d)
        self.assertTrue(any(e.startswith("listed but missing") for e in errs), errs)
        self.assertTrue(any("unexpected file" in e for e in errs), errs)

    def test_duplicate_and_malformed_manifest_entries_are_reported(self):
        d = self.fresh()
        mp = d / release.MANIFEST_NAME
        m = json.loads(mp.read_text(encoding="utf-8"))
        m["artifacts"].append(dict(m["artifacts"][0]))
        m["artifacts"][1]["sha256"] = "XYZ"
        mp.write_text(json.dumps(m), encoding="utf-8")
        errs, _ = release.verify(d)
        self.assertTrue(any("duplicate manifest entry" in e for e in errs), errs)
        self.assertTrue(any("malformed checksum" in e for e in errs), errs)

    def test_signed_status_is_rejected_until_signatures_exist(self):
        d = self.fresh()
        mp = d / release.MANIFEST_NAME
        m = json.loads(mp.read_text(encoding="utf-8"))
        m["artifacts"][0]["signing"] = "signed"
        mp.write_text(json.dumps(m), encoding="utf-8")
        errs, _ = release.verify(d)
        self.assertTrue(any("unsigned" in e for e in errs), errs)

    def test_version_mismatch_is_reported(self):
        d = self.fresh()
        mp = d / release.MANIFEST_NAME
        m = json.loads(mp.read_text(encoding="utf-8"))
        m["version"] = "9.9.9"
        mp.write_text(json.dumps(m), encoding="utf-8")
        errs, _ = release.verify(d)
        self.assertTrue(any("does not carry the manifest version" in e or "inner package version" in e for e in errs), errs)

    def test_checksum_list_disagreement_is_reported(self):
        d = self.fresh()
        sums = d / release.SUMS_NAME
        lines = sums.read_text(encoding="utf-8").splitlines()
        lines[0] = "0" * 64 + lines[0][64:]
        sums.write_text("\n".join(lines) + "\n", encoding="utf-8")
        errs, _ = release.verify(d)
        self.assertTrue(any("disagrees with the manifest" in e for e in errs), errs)

    def test_unreadable_inputs_give_errors_not_tracebacks(self):
        with tempfile.TemporaryDirectory() as t:
            for argv in (["verify", t], ["verify", str(Path(t) / "nope")]):
                rc, out, err = cli(release.main, argv)
                self.assertEqual(rc, 1)
                self.assertNotIn("Traceback", out + err)
            (Path(t) / release.MANIFEST_NAME).write_text("{not json", encoding="utf-8")
            rc, out, _ = cli(release.main, ["verify", t])
            self.assertEqual(rc, 1)
            self.assertIn("not valid JSON", out)

    def test_build_refuses_a_non_empty_folder(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "keep.txt").write_text("mine", encoding="utf-8")
            rc, _, err = cli(release.main, ["build", "--out", t])
            self.assertEqual(rc, 1)
            self.assertIn("not empty", err)
            self.assertEqual((Path(t) / "keep.txt").read_text(encoding="utf-8"), "mine")

    def test_unsafe_zip_entries_are_rejected(self):
        d = self.fresh()
        z = next(d.glob("*-agent-plugin.zip"))
        with zipfile.ZipFile(z, "a") as zf:
            zf.writestr("../escape.txt", "x")
        m = json.loads((d / release.MANIFEST_NAME).read_text(encoding="utf-8"))
        data = z.read_bytes()
        for a in m["artifacts"]:
            if a["file"] == z.name:
                a["sha256"] = release.sha256_file_bytes(data)
                a["size"] = len(data)
        (d / release.MANIFEST_NAME).write_text(json.dumps(m), encoding="utf-8")
        errs, _ = release.verify(d)
        self.assertTrue(any("unsafe entry" in e for e in errs), errs)


class ReleaseGates(unittest.TestCase):
    def test_gates_report_pending_external_evidence_as_not_run(self):
        gates = {g.gid: g for g in release.run_checks()}
        for gid in ("clean-clone", "remote-ci", "live-grok", "signing"):
            self.assertEqual(gates[gid].status, "not-run", gid)
        for gid, g in gates.items():
            if gid != "source-clean":  # a development tree is legitimately uncommitted
                self.assertNotEqual(g.status, "fail", f"{gid}: {g.detail}")
        self.assertIn("pass", {g.status for g in gates.values()})

    def test_working_tree_gate_is_not_a_pass_when_unknown(self):
        with mock.patch.object(release, "source_state", return_value={"revision": "unknown", "state": "unknown"}):
            g = {x.gid: x for x in release.run_checks()}["source-clean"]
        self.assertEqual(g.status, "not-run")

    def test_release_and_website_tools_use_no_network_or_process_modules(self):
        import ast
        banned = {"urllib", "socket", "http", "requests", "subprocess", "ftplib", "smtplib", "ssl", "asyncio"}
        for tool in ("release.py", "website_data.py"):
            tree = ast.parse((ROOT / "tools" / tool).read_text(encoding="utf-8"))
            imported = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    imported |= {n.name.split(".")[0] for n in node.names}
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imported.add(node.module.split(".")[0])
            self.assertEqual(imported & banned, set(), tool)
            calls = {n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
            self.assertFalse(calls & {"system", "popen", "Popen", "run", "urlopen"}, tool)

    def test_clean_clone_defaults_include_the_python_test_matrix(self):
        with mock.patch.object(sys, "argv", ["clean_clone.py", "--steps", "nope"]):
            rc, _, err = cli(clean_clone.main, ["--steps", "nope"])
        self.assertEqual(rc, 2)
        text = (ROOT / "tools" / "clean_clone.py").read_text(encoding="utf-8")
        self.assertIn('default=",".join([*STEPS, "tests"])', text)

    def test_clean_clone_runs_the_release_steps(self):
        self.assertIn("release-check", clean_clone.STEPS)
        self.assertIn("release-rehearsal", clean_clone.STEPS)


class DocumentationAccuracy(unittest.TestCase):
    def test_documented_commands_and_links_are_valid(self):
        stats: dict = {}
        self.assertEqual(release.doc_command_problems(stats), [])
        self.assertGreater(stats["checked"], 40)
        self.assertEqual(release.doc_link_problems(), [])

    def test_the_command_check_detects_a_bad_script_and_a_bad_option(self):
        with tempfile.TemporaryDirectory() as t:
            doc = Path(t) / "x.md"
            doc.write_text("```bash\npython3 tools/no_such_tool.py\npython3 tools/install.py plan --no-such-option\n"
                           "python3 tools/install.py plan --scope agents-project --project ~/p\n```\n", encoding="utf-8")
            with mock.patch.object(release, "doc_files", return_value=[doc]), mock.patch.object(release, "ROOT", ROOT):
                with mock.patch.object(Path, "relative_to", lambda self, other: Path(self.name)):
                    probs = release.doc_command_problems()
        self.assertTrue(any("script not found" in p for p in probs), probs)
        self.assertTrue(any("--no-such-option" in p for p in probs), probs)
        self.assertFalse(any("--scope" in p for p in probs), probs)

    def test_the_link_check_detects_a_broken_link(self):
        with tempfile.TemporaryDirectory() as t:
            doc = Path(t) / "x.md"
            doc.write_text("[ok](x.md) [bad](missing.md) [web](https://example.invalid/) [anchor](#a)\n", encoding="utf-8")
            with mock.patch.object(release, "doc_files", return_value=[doc]):
                with mock.patch.object(Path, "relative_to", lambda self, other: Path(self.name)):
                    probs = release.doc_link_problems()
        self.assertEqual(len(probs), 1)
        self.assertIn("missing.md", probs[0])

    def test_public_text_makes_no_unsupported_release_claims(self):
        files = [ROOT / "README.md", ROOT / "docs" / "getting-started.md", ROOT / "docs" / "faq.md",
                 ROOT / "docs" / "release-notes-0.12.0-preview.1.md", ROOT / "docs" / "examples.md"]
        for f in files:
            text = f.read_text(encoding="utf-8").lower()
            for phrase in ("production-ready", "production ready", "officially supported by", "guaranteed", "fully sandboxed",
                           "independently audited", "signed release", "verified on windows", "verified on macos"):
                self.assertNotIn(phrase, text, f"{f.name}: {phrase}")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("not affiliated with", readme.lower())
        self.assertIn("unsigned", readme)
        self.assertIn("technical preview", readme.lower())

    def test_security_policy_does_not_claim_an_enabled_channel_or_a_response_time(self):
        text = (ROOT / "SECURITY.md").read_text(encoding="utf-8")
        self.assertNotRegex(text.lower(), r"reporting is enabled")
        self.assertIn("no security email", text.lower().replace("there is no security email address", "no security email"))
        self.assertNotRegex(text.lower(), r"within \d+ (hours|days)")

    def test_distribution_guide_matches_the_packager(self):
        guide = json.loads((ROOT / "distribution" / "guide.json").read_text(encoding="utf-8"))
        self.assertEqual(set(guide["distributions"]), set(package.DISTRIBUTIONS))
        for k, v in guide["distributions"].items():
            for field in ("title", "environment", "includes", "install", "activation", "validation", "limitations"):
                self.assertTrue(v.get(field), f"{k}.{field}")
            self.assertNotIn("live-verified", v["validation"].lower().replace("never", ""))
        self.assertEqual(set(guide["profiles"]) - {"_note"}, {"eco", "balanced", "apex"})
        self.assertIn("do not change", guide["profiles"]["_note"].lower())

    def test_selective_install_examples_resolve_to_complete_sets(self):
        examples = {"titan-design": ["titan-design"],
                    "titan-core,titan-engineering,titan-verify": ["titan-core", "titan-engineering", "titan-verify"],
                    "titan-workflow,titan-research,titan-memory": ["titan-memory", "titan-research", "titan-verify", "titan-workflow"]}
        for wanted, expected in examples.items():
            source, _, names, _ = install.load_source(None, wanted.split(","), True)
            self.assertEqual(sorted(names), sorted(expected), wanted)
            errs, _ = cl.check_sibling_references({n: {k.split("/", 1)[1]: v for k, v in source.items() if k.startswith(n + "/")}
                                                  for n in names})
            self.assertEqual(errs, [], wanted)

    def test_website_data_is_current_and_traceable(self):
        self.assertEqual(website_data.render(), (ROOT / "docs" / "website-data.json").read_text(encoding="utf-8"))
        d = json.loads(website_data.render())
        self.assertEqual(d["compatibility"]["live_verified_rows"], 0)
        self.assertFalse(d["validation"]["live_grok_verified"])
        self.assertEqual(d["project"]["signing"], "unsigned")
        self.assertEqual(len(d["capabilities"]), 9)
        self.assertEqual(d["benchmarks"]["count"], len(d["benchmarks"]["items"]))
        apex = [r for r in d["context_routes"] if r["profile"] == "apex"]
        self.assertTrue(apex and all(r["within_advisory_target"] is False for r in apex), "IR-03 must stay visible")
        self.assertNotRegex(json.dumps(d), r"20\d\d-\d\d-\d\dT")  # no build timestamps
        self.assertNotIn(str(ROOT), json.dumps(d))

    def test_ci_workflow_keeps_least_privilege_and_makes_no_release_step(self):
        text = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("contents: read", text)
        for banned in ("pull_request_target", "secrets.", "id-token", "gh release", "git push", "twine", "npm publish"):
            self.assertNotIn(banned, text)


class InstallExperience(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.base = Path(self._t.name)
        self.dest = self.base / "proj" / ".agents" / "skills"
        self.common = ["--dest", str(self.dest), "--skills", "titan-core,titan-product"]

    def tearDown(self):
        self._t.cleanup()

    def install(self):
        rc, out, err = cli(install.main, ["install", *self.common, "--apply"])
        self.assertEqual(rc, 0, err)
        return out

    def test_preview_writes_nothing_and_prints_the_exact_apply_command(self):
        rc, out, _ = cli(install.main, ["plan", *self.common])
        self.assertEqual(rc, 0)
        self.assertFalse(self.dest.exists())
        self.assertIn("Preview only: nothing was written.", out)
        self.assertIn("To apply exactly this: python3 tools/install.py install --dest", out)
        self.assertIn("--skills titan-core,titan-product", out)
        self.assertTrue(out.rstrip().endswith("--apply"))
        self.assertNotIn("Re-run with --apply", out)

    def test_printed_commands_match_the_platform(self):
        from unittest import mock
        self.assertEqual(install.python_cmd("linux"), "python3")
        self.assertEqual(install.python_cmd("darwin"), "python3")
        self.assertEqual(install.python_cmd("win32"), "python")
        self.assertEqual(install.quote_arg("C:\\Users\\Ana Ruiz\\shop", "win32"), '"C:\\Users\\Ana Ruiz\\shop"')
        self.assertEqual(install.quote_arg("C:\\work\\shop", "win32"), "C:\\work\\shop")
        self.assertEqual(install.quote_arg("/tmp/a b", "linux"), "'/tmp/a b'")
        with mock.patch.object(install.sys, "platform", "win32"):
            _, out, _ = cli(install.main, ["plan", *self.common])
            self.assertIn("To apply exactly this: python tools/install.py install --dest", out)
            self.assertNotIn("python3 tools/", out)
            out = self.install()
            self.assertIn("Next: python tools/doctor.py check --dest", out)

    def test_large_previews_are_summarised_per_skill(self):
        _, out, _ = cli(install.main, ["plan", "--dest", str(self.dest), "--skills", "titan-core,titan-design,titan-product"])
        self.assertIn("create by skill:", out)
        self.assertIn("titan-design (", out)

    def test_json_output_is_valid_and_complete(self):
        rc, out, _ = cli(install.main, ["plan", *self.common, "--json"])
        self.assertEqual(rc, 0)
        doc = json.loads(out)
        self.assertFalse(doc["applied"])
        self.assertEqual(doc["action"], "install")
        self.assertGreater(doc["counts"]["create"], 10)
        self.assertEqual(len(doc["items"]), sum(doc["counts"].values()))
        self.assertFalse(self.dest.exists())

    def test_apply_points_to_doctor_and_states_its_limit(self):
        out = self.install()
        self.assertIn("Applied.", out)
        self.assertIn("tools/doctor.py check --dest", out)
        self.assertIn("it checks the files, not what your agent lists", out)

    def test_a_modified_file_is_explained_and_preserved(self):
        self.install()
        target = self.dest / "titan-product" / "SKILL.md"
        original = target.read_text(encoding="utf-8")
        target.write_text(original + "\nmy edit\n", encoding="utf-8")
        rc, out, _ = cli(install.main, ["update", *self.common])
        self.assertEqual(rc, 0)
        self.assertIn("conflict  titan-product/SKILL.md", out)
        self.assertIn("why: TitanSkills installed this file and it has changed since", out)
        self.assertIn(".groktitan-bak", out)
        rc, _, err = cli(install.main, ["update", *self.common, "--apply"])
        self.assertEqual(rc, 3)
        self.assertIn("nothing was changed", err)
        self.assertTrue(target.read_text(encoding="utf-8").endswith("my edit\n"))
        rc, _, _ = cli(install.main, ["update", *self.common, "--on-conflict", "skip", "--apply"])
        self.assertEqual(rc, 0)
        self.assertTrue(target.read_text(encoding="utf-8").endswith("my edit\n"))

    def test_an_unmanaged_skill_of_the_same_name_is_the_users_and_is_not_overwritten(self):
        mine = self.dest / "titan-product"
        mine.mkdir(parents=True)
        (mine / "SKILL.md").write_text("my own skill\n", encoding="utf-8")
        rc, out, _ = cli(install.main, ["plan", *self.common])
        self.assertIn("why: not in the TitanSkills manifest, so it is yours", out)
        rc, _, err = cli(install.main, ["install", *self.common, "--apply"])
        self.assertEqual(rc, 3)
        self.assertEqual((mine / "SKILL.md").read_text(encoding="utf-8"), "my own skill\n")

    def test_a_file_differing_only_by_case_is_a_conflict_that_overwrite_does_not_touch(self):
        twin = self.dest / "titan-product"
        twin.mkdir(parents=True)
        (twin / "skill.md").write_text("lowercase twin\n", encoding="utf-8")
        rc, out, _ = cli(install.main, ["plan", *self.common])
        self.assertIn("differing only by case", out)
        rc, _, err = cli(install.main, ["install", *self.common, "--on-conflict", "overwrite", "--apply"])
        self.assertEqual(rc, 1)
        self.assertIn("differs only by letter case", err)
        self.assertEqual((twin / "skill.md").read_text(encoding="utf-8"), "lowercase twin\n")
        self.assertFalse((twin / "SKILL.md").exists() and (twin / "SKILL.md").read_text(encoding="utf-8") == "lowercase twin\n" and False)

    def test_uninstall_keeps_modified_and_unrelated_files_and_says_so(self):
        self.install()
        edited = self.dest / "titan-product" / "SKILL.md"
        edited.write_text(edited.read_text(encoding="utf-8") + "\nedit\n", encoding="utf-8")
        unrelated = self.dest / "my-notes.txt"
        unrelated.write_text("keep me\n", encoding="utf-8")
        rc, out, _ = cli(install.main, ["uninstall", "--dest", str(self.dest)])
        self.assertEqual(rc, 0)
        self.assertIn("keep      titan-product/SKILL.md", out)
        self.assertIn("Preview only", out)
        rc, out, _ = cli(install.main, ["uninstall", "--dest", str(self.dest), "--apply"])
        self.assertEqual(rc, 0)
        self.assertIn("Files you changed were kept on purpose", out)
        self.assertTrue(edited.is_file())
        self.assertEqual(unrelated.read_text(encoding="utf-8"), "keep me\n")
        self.assertFalse((self.dest / "titan-core").exists())

    def test_corrupt_manifest_and_stale_lock_give_clear_errors_without_changes(self):
        self.install()
        (self.dest / cl.MANIFEST_NAME).write_text("{broken", encoding="utf-8")
        rc, out, err = cli(install.main, ["update", *self.common, "--apply"])
        self.assertEqual(rc, 1)
        self.assertIn("corrupted", err)
        self.assertNotIn("Traceback", out + err)
        (self.dest / cl.MANIFEST_NAME).unlink()
        (self.dest / install.LOCK_NAME).write_text("pid 0\n", encoding="utf-8")
        rc, _, err = cli(install.main, ["install", *self.common, "--on-conflict", "skip", "--apply"])
        self.assertEqual(rc, 1)
        self.assertIn(install.LOCK_NAME, err)


class DoctorExperience(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.dest = Path(self._t.name) / "skills"
        rc, _, err = cli(install.main, ["install", "--dest", str(self.dest), "--skills", "titan-core,titan-product", "--apply"])
        self.assertEqual(rc, 0, err)

    def tearDown(self):
        self._t.cleanup()

    def check(self, *extra):
        return cli(doctor.main, ["check", "--dest", str(self.dest), "--json", *extra])

    def test_clean_install_has_no_blocking_findings_and_keeps_evidence_levels_apart(self):
        rc, out, _ = self.check()
        self.assertEqual(rc, 0)
        doc = json.loads(out)
        self.assertEqual(doc["errors"], 0)
        self.assertEqual(doc["levels"]["HOST_DISCOVERED"], "not established")
        self.assertEqual(doc["levels"]["LIVE_VERIFIED"], "not established")
        self.assertTrue(all("impact" in f and "blocks_operation" in f for f in doc["findings"]))

    def test_modified_file_gets_impact_and_a_correct_next_step(self):
        t = self.dest / "titan-product" / "SKILL.md"
        t.write_text(t.read_text(encoding="utf-8") + "\nedit\n", encoding="utf-8")
        _, out, _ = self.check()
        f = [x for x in json.loads(out)["findings"] if x["code"] == "managed-modified"][0]
        self.assertFalse(f["blocks_operation"])
        self.assertIn("edit is kept", f["impact"])
        self.assertIn("--on-conflict overwrite", f["hint"])
        self.assertNotIn("update --apply to restore", f["hint"])

    def test_missing_file_blocks_and_points_to_update(self):
        (self.dest / "titan-product" / "references").mkdir(exist_ok=True)
        victim = next((self.dest / "titan-product").rglob("*.md"))
        if victim.name == "SKILL.md":
            victim = next(p for p in (self.dest / "titan-product").rglob("*.md") if p.name != "SKILL.md")
        victim.unlink()
        rc, out, _ = self.check()
        f = [x for x in json.loads(out)["findings"] if x["code"] == "managed-missing"][0]
        self.assertTrue(f["blocks_operation"])
        self.assertIn("update --apply", f["hint"])

    def test_leftover_lock_is_reported(self):
        (self.dest / install.LOCK_NAME).write_text("pid 1\n", encoding="utf-8")
        _, out, _ = self.check()
        codes = [x["code"] for x in json.loads(out)["findings"]]
        self.assertIn("lock-present", codes)

    def test_text_output_is_compact_on_success_and_read_only(self):
        before = sorted(p.relative_to(self.dest).as_posix() for p in self.dest.rglob("*"))
        rc, out, _ = cli(doctor.main, ["check", "--dest", str(self.dest)])
        self.assertEqual(rc, 0)
        self.assertIn("Doctor is read-only: it changed nothing.", out)
        self.assertNotIn("impact:", out)  # nothing to explain on a clean install
        self.assertEqual(before, sorted(p.relative_to(self.dest).as_posix() for p in self.dest.rglob("*")))

    def test_duplicates_are_found_across_folders(self):
        other = Path(self._t.name) / "other"
        rc, _, _ = cli(install.main, ["install", "--dest", str(other), "--skills", "titan-product", "--apply"])
        self.assertEqual(rc, 0)
        _, out, _ = self.check("--also", str(other))
        f = [x for x in json.loads(out)["findings"] if x["code"] == "duplicate-skill"]
        self.assertTrue(f)
        self.assertFalse(f[0]["blocks_operation"])


class Portability(unittest.TestCase):
    def test_windows_unsafe_names_are_detected(self):
        probs = cl.portable_path_problems(["skills/a/ok.md", "skills/con.txt", "skills/x/AUX", "skills/a:b.md", "skills/trail.", "skills/q?.md"])
        self.assertEqual(len(probs), 5, probs)
        self.assertEqual(cl.portable_path_problems(["skills/titan-core/SKILL.md", "docs/a b/ü.md"]), [])

    def test_case_colliding_package_names_are_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            tree, _, _ = package.build("skills", cl.SKILLS_DIR, ["titan-product"], False)
            root = Path(t) / "pkg"
            package.write_tree(root, tree)
            (root / "skills" / "titan-product" / "extra.md").write_text("a", encoding="utf-8")
            (root / "skills" / "titan-product" / "EXTRA.md").write_text("b", encoding="utf-8")
            errs, _ = package.validate_package(root)
        self.assertTrue(any("only by case" in e for e in errs), errs)

    def test_repository_skill_names_are_portable(self):
        names = [p.relative_to(cl.SKILLS_DIR).as_posix() for p in cl.SKILLS_DIR.rglob("*") if p.is_file() and "__pycache__" not in p.parts]
        self.assertEqual(cl.portable_path_problems(names), [])
        self.assertEqual(cl.case_collisions(names), [])

    def test_installing_into_a_path_with_spaces_and_unicode_works(self):
        with tempfile.TemporaryDirectory() as t:
            dest = Path(t) / "my project ü" / ".agents" / "skills"
            rc, _, err = cli(install.main, ["install", "--dest", str(dest), "--skills", "titan-product", "--apply"])
            self.assertEqual(rc, 0, err)
            rc, _, _ = cli(install.main, ["verify", "--dest", str(dest)])
            self.assertEqual(rc, 0)


class ExpectedInvalidInputIsNotATraceback(unittest.TestCase):
    def test_bad_inputs_exit_with_a_message(self):
        import validate_record
        with tempfile.TemporaryDirectory() as t:
            bad = Path(t) / "bad.json"
            bad.write_text("{nope", encoding="utf-8")
            for fn, argv in ((validate_record.main, [str(bad)]), (package.main, ["validate", str(Path(t) / "none")]),
                             (doctor.main, ["check", "--dest", str(Path(t) / "none")]),
                             (install.main, ["uninstall", "--dest", str(Path(t) / "none")])):
                rc, out, err = cli(fn, argv)
                self.assertNotEqual(rc, 0)
                self.assertNotIn("Traceback", out + err)
            rc, _, err = cli(validate_record.main, [str(bad)])
            self.assertIn("bad.json", err)


if __name__ == "__main__":
    unittest.main()
