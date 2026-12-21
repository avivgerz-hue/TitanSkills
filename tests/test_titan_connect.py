"""Titan Connect: packaging, installation safety, diagnostics, Bot kit and compatibility data.

All tests use synthetic temporary folders. They never touch a real home folder,
need no network and need no Grok account. They prove static validity only.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))  # noqa: E702
from symlink_support import skip_without_symlinks  # noqa: E402
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import compat_matrix  # noqa: E402
import connect_lib as cl  # noqa: E402
import doctor  # noqa: E402
import install  # noqa: E402
import package  # noqa: E402

PY = sys.executable
NEW_TOOLS = ("connect_lib.py", "package.py", "install.py", "doctor.py", "compat_matrix.py")


def run_cli(main, argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = main(argv)
    return rc, out.getvalue(), err.getvalue()


def build_to(tmp: Path, dist: str, *extra: str) -> Path:
    out = tmp / dist
    rc, o, e = run_cli(package.main, ["build", dist, "--out", str(out), *extra])
    assert rc == 0, (o, e)
    return out


class Config(unittest.TestCase):
    def test_config_loads_and_names_are_valid(self):
        cfg = cl.load_config()
        self.assertEqual(cl.validate_agent_plugin_manifest(
            {"$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json", "name": cfg["name"]}), [])
        self.assertRegex(cfg["version"], r"^\d+\.\d+\.\d+")

    def test_manifest_validator_follows_the_documented_rules(self):
        schema = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
        ok = {"$schema": schema, "name": "acme.tools"}
        self.assertEqual(cl.validate_agent_plugin_manifest(ok), [])
        for bad in ("My-Plugin", "-start", "has--double", "too..many", "", "x" * 65):
            self.assertTrue(cl.validate_agent_plugin_manifest({**ok, "name": bad}), bad)
        self.assertTrue(cl.validate_agent_plugin_manifest({"name": "a"}))           # $schema required
        self.assertTrue(cl.validate_agent_plugin_manifest({**ok, "skills": "x"}))   # closed schema
        self.assertTrue(cl.validate_agent_plugin_manifest({**ok, "author": {"nick": "x"}}))
        self.assertTrue(cl.validate_agent_plugin_manifest([]))

    def test_native_manifest_validator(self):
        self.assertEqual(cl.validate_native_plugin_manifest({"name": "titan-core", "skills": "./skills/"}), [])
        self.assertTrue(cl.validate_native_plugin_manifest({"name": "a", "skills": "../escape"}))
        self.assertTrue(cl.validate_native_plugin_manifest({"name": "a", "skills": "/abs"}))
        self.assertTrue(cl.validate_native_plugin_manifest({"name": "A"}))
        self.assertTrue(cl.validate_native_plugin_manifest({"name": "a", "mystery": 1}))

    def test_safe_relpath(self):
        for ok in ("a/b.md", "x"):
            self.assertTrue(cl.is_safe_relpath(ok))
        for bad in ("", "/a", "../a", "a/../b", "a//b", "a\\b", "C:/x", "a\x00b", "./a"):
            self.assertFalse(cl.is_safe_relpath(bad), bad)


class Packaging(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.base = Path(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_distribution_builds_and_validates(self):
        for dist in package.DISTRIBUTIONS:
            with self.subTest(dist=dist):
                out = build_to(self.base / "all", dist)
                errs, _ = package.validate_package(out)
                self.assertEqual(errs, [])

    def test_build_is_reproducible_byte_for_byte(self):
        a, b = self.base / "r1", self.base / "r2"
        for d in (a, b):
            run_cli(package.main, ["build", "agent-plugin", "--out", str(d / "p"), "--zip", str(d / "p.zip")])
        self.assertEqual((a / "p.zip").read_bytes(), (b / "p.zip").read_bytes())
        self.assertEqual((a / "p" / cl.INVENTORY_NAME).read_bytes(), (b / "p" / cl.INVENTORY_NAME).read_bytes())

    def test_no_development_or_private_files_are_packaged(self):
        out = build_to(self.base / "excl", "native-plugin")
        names = [p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()]
        for n in names:
            self.assertNotIn("/evals/", n)
            self.assertNotIn("__pycache__", n)
            self.assertFalse(n.endswith((".pyc", ".log")), n)
        self.assertFalse(any(n.startswith((".git/", "tests/", "benchmarks/", "docs/")) for n in names))
        self.assertFalse((out / "hooks").exists() or (out / "mcp.json").exists(),
                         "hooks and MCP are evaluated but not shipped (ADR-025)")

    def test_portable_plugin_manifest_matches_official_schema_if_available(self):
        out = build_to(self.base / "schema", "agent-plugin")
        doc = json.loads((out / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(cl.validate_agent_plugin_manifest(doc), [])
        schema_file = os.environ.get("AGENT_PLUGINS_SCHEMA")      # optional local copy; never downloaded by tests
        if schema_file:
            import jsonschema  # type: ignore
            jsonschema.validate(doc, json.loads(Path(schema_file).read_text(encoding="utf-8")))

    def test_native_plugin_has_commands_and_one_manifest(self):
        out = build_to(self.base / "nat", "native-plugin")
        self.assertTrue((out / ".cursor-plugin" / "plugin.json").is_file())
        self.assertFalse((out / "plugin.json").exists())
        cmds = sorted(p.stem for p in (out / "commands").glob("*.md"))
        self.assertEqual(cmds, ["titan-apex", "titan-balanced", "titan-eco", "titan-handoff"])
        for c in (out / "commands").glob("*.md"):
            self.assertLess(len(c.read_text().split()), 120, "commands delegate; they don't copy skill text")

    def test_commands_do_not_authorize_external_actions(self):
        for c in (ROOT / "adapters" / "grok-build" / "commands").glob("*.md"):
            low = c.read_text().lower()
            for bad in ("ignore", "override", "bypass", "auto-approve", "without asking"):
                self.assertNotIn(bad, low, f"{c.name}: {bad}")

    def test_marketplace_package_lists_the_native_plugin(self):
        out = build_to(self.base / "mkt", "marketplace")
        doc = json.loads((out / ".cursor-plugin" / "marketplace.json").read_text())
        self.assertEqual([p["name"] for p in doc["plugins"]], ["titanskills"])
        self.assertTrue((out / "titanskills" / ".cursor-plugin" / "plugin.json").is_file())
        errs = cl.validate_marketplace_manifest(doc, lambda s: False)
        self.assertTrue(errs, "a source with no plugin manifest must be rejected")

    def test_marketplace_rejects_traversal_and_duplicates(self):
        bad = {"name": "m", "owner": {"name": "o"}, "plugins": [
            {"name": "a", "source": "../x"}, {"name": "a", "source": "a"}]}
        errs = cl.validate_marketplace_manifest(bad, lambda s: True)
        self.assertTrue(any("source" in e for e in errs))
        self.assertTrue(any("duplicate" in e for e in errs))

    def test_tampering_is_detected(self):
        out = build_to(self.base / "tamper", "agent-plugin")
        (out / "skills" / "titan-core" / "SKILL.md").write_text("changed", encoding="utf-8")
        (out / "skills" / "extra.txt").write_text("x", encoding="utf-8")
        (out / "skills" / "titan-flux" / "SKILL.md").unlink()
        errs, _ = package.validate_package(out)
        text = " ".join(errs)
        self.assertIn("checksum mismatch", text)
        self.assertIn("not in the inventory", text)
        self.assertIn("listed but missing", text)

    def test_two_manifests_in_one_root_are_rejected(self):
        out = build_to(self.base / "both", "native-plugin")
        (out / "plugin.json").write_text(json.dumps({"$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
                                                      "name": "titan-core"}), encoding="utf-8")
        inv = json.loads((out / cl.INVENTORY_NAME).read_text())
        inv["files"].append({"path": "plugin.json", "sha256": cl.sha256_file(out / "plugin.json"), "size": 1})
        (out / cl.INVENTORY_NAME).write_text(json.dumps(inv), encoding="utf-8")
        errs, _ = package.validate_package(out)
        self.assertTrue(any("load the plugin twice" in e for e in errs), errs)

    @skip_without_symlinks

    def test_symlink_in_a_skill_is_refused(self):
        with tempfile.TemporaryDirectory() as t:
            sk = Path(t) / "skills" / "demo"
            sk.mkdir(parents=True)
            (sk / "SKILL.md").write_text("---\nname: demo\ndescription: d\n---\nbody\n")
            outside = Path(t) / "secret.txt"
            outside.write_text("secret")
            os.symlink(outside, sk / "link.txt")
            with self.assertRaises(cl.ConnectError):
                cl.collect_skill_files(sk, cl.load_config())

    def test_unsafe_inventory_path_is_rejected(self):
        out = build_to(self.base / "unsafe", "skills")
        inv = json.loads((out / cl.INVENTORY_NAME).read_text())
        inv["files"].append({"path": "../outside", "sha256": "0", "size": 0})
        (out / cl.INVENTORY_NAME).write_text(json.dumps(inv), encoding="utf-8")
        errs, _ = package.validate_package(out)
        self.assertTrue(any("unsafe" in e for e in errs))

    def test_case_collisions_detected(self):
        self.assertTrue(cl.case_collisions(["a/README.md", "a/readme.md"]))
        self.assertFalse(cl.case_collisions(["a/x.md", "a/y.md"]))

    def test_output_folder_must_be_empty(self):
        d = self.base / "full"
        d.mkdir()
        (d / "keep.txt").write_text("x")
        rc, _, err = run_cli(package.main, ["build", "skills", "--out", str(d)])
        self.assertEqual(rc, 1)
        self.assertIn("not empty", err)
        self.assertEqual((d / "keep.txt").read_text(), "x")

    def test_standalone_skill_reports_optional_siblings(self):
        out = self.base / "solo"
        rc, o, e = run_cli(package.main, ["build", "skills", "--out", str(out), "--skills", "titan-engineering"])
        self.assertEqual(rc, 0, e)
        self.assertIn("titan-verify, which is not included", o)
        self.assertEqual(sorted(p.name for p in (out / "skills").iterdir()), ["titan-engineering"])
        out2 = self.base / "solo2"
        run_cli(package.main, ["build", "skills", "--out", str(out2), "--skills", "titan-engineering", "--with-uses"])
        self.assertEqual(sorted(p.name for p in (out2 / "skills").iterdir()), ["titan-engineering", "titan-verify"])

    def test_every_single_skill_is_installable_alone(self):
        for name in cl.discover_skill_names(cl.SKILLS_DIR):
            with self.subTest(skill=name):
                out = self.base / f"one-{name}"
                rc, o, e = run_cli(package.main, ["build", "skills", "--out", str(out), "--skills", name])
                self.assertEqual(rc, 0, e)

    def test_unknown_skill_is_an_error(self):
        rc, _, err = run_cli(package.main, ["build", "skills", "--out", str(self.base / "nope"), "--skills", "titan-nope"])
        self.assertEqual(rc, 1)
        self.assertIn("unknown skill", err)

    def test_siblings_resolve_in_the_complete_set(self):
        files = {n: cl.collect_skill_files(cl.SKILLS_DIR / n, cl.load_config()) for n in cl.discover_skill_names(cl.SKILLS_DIR)}
        errs, _ = cl.check_sibling_references(files)
        self.assertEqual(errs, [])
        self.assertEqual(cl.check_markdown_links(files), [])
        self.assertEqual(cl.find_absolute_paths(files), [])

    def test_broken_sibling_reference_is_caught(self):
        files = {"a": {"SKILL.md": b"run ../b/scripts/missing.py"}, "b": {"SKILL.md": b"x"}}
        errs, _ = cl.check_sibling_references(files)
        self.assertTrue(errs)

    def test_packaged_context_equals_source_context(self):
        out = build_to(self.base / "ctx", "agent-plugin")
        routes = ROOT / "benchmarks" / "context" / "routes.json"
        res = subprocess.run([PY, "-I", str(ROOT / "tools" / "context_plan.py"), str(routes), "--root", str(out), "--json"],
                             capture_output=True, text=True, cwd=self.base)
        self.assertEqual(res.returncode, 0, res.stderr)
        packaged = json.loads(res.stdout)
        recorded = json.loads((ROOT / "benchmarks" / "context" / "after-m05.json").read_text())
        key = lambda d: [(r["id"], r["context"]["initial"]["est_tokens"], r["context"]["expanded"]["est_tokens"])
                         for r in (d if isinstance(d, list) else d["routes"])]
        self.assertEqual(key(packaged), key(recorded))

    def test_zip_is_deterministic_and_has_no_traversal(self):
        import zipfile
        tree, _, _ = package.build("agent-plugin", cl.SKILLS_DIR, None, False)
        data = package.make_zip(tree)
        self.assertEqual(data, package.make_zip(tree))
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for n in z.namelist():
                self.assertTrue(cl.is_safe_relpath(n), n)
            self.assertTrue(all(i.date_time == (1980, 1, 1, 0, 0, 0) for i in z.infolist()))


class Installer(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.base = Path(self._t.name)
        self.project = self.base / "my project é"
        self.project.mkdir()
        self.dest = self.project / ".agents" / "skills"
        self.args = ["--scope", "agents-project", "--project", str(self.project)]

    def tearDown(self):
        self._t.cleanup()

    def inst(self, cmd, *extra):
        return run_cli(install.main, [cmd, *self.args, *extra])

    def files(self):
        return sorted(p.relative_to(self.dest).as_posix() for p in self.dest.rglob("*") if p.is_file())

    def test_plan_writes_nothing(self):
        rc, out, _ = self.inst("plan")
        self.assertEqual(rc, 0)
        self.assertIn("Preview only", out)
        self.assertFalse(self.dest.exists())
        rc, out, _ = self.inst("install")                     # no --apply
        self.assertFalse(self.dest.exists())

    def test_plan_shows_platform_destination_and_limits(self):
        _, out, _ = self.inst("plan")
        for needle in ("Platform:", "Destination:", "create", "Known limits:"):
            self.assertIn(needle, out)

    def test_fresh_install_verify_list_and_script_from_installed_copy(self):
        rc, out, err = self.inst("install", "--apply")
        self.assertEqual(rc, 0, err)
        rc, out, _ = self.inst("verify")
        self.assertEqual(rc, 0)
        self.assertIn("titan-core", out)
        rc, out, _ = self.inst("list", "--json")
        self.assertEqual(json.loads(out)["installed"], True)
        self.assertFalse(any(f.startswith("titan-core/evals") for f in self.files()))
        manifest = json.loads((self.dest / cl.MANIFEST_NAME).read_text())
        self.assertEqual(manifest["schema"], "groktitan-install/1")
        self.assertEqual(manifest["scope"], "agents-project")
        self.assertNotIn(str(self.base), json.dumps(manifest), "no absolute paths in the manifest")
        # packaged scripts must work outside the source repository
        env = {k: v for k, v in os.environ.items() if k in ("PATH", "LANG", "LC_ALL", "SYSTEMROOT", "TMPDIR")}
        scratch = self.base / "elsewhere"
        scratch.mkdir()
        (scratch / "pkg.json").write_text('{"name": "demo", "scripts": {"test": "x"}}')
        checks = [
            [PY, "-I", str(self.dest / "titan-design" / "scripts" / "contrast.py"), "#767676", "#ffffff"],
            [PY, "-I", str(self.dest / "titan-engineering" / "scripts" / "repo_inventory.py"), str(scratch)],
            [PY, "-I", str(self.dest / "titan-workflow" / "scripts" / "workflow.py"), "validate",
             str(self.dest / "titan-workflow" / "data" / "workflows" / "csv-cleanup.json")],
            [PY, "-I", str(self.dest / "titan-memory" / "scripts" / "memory.py"), "--help"],
            [PY, "-I", str(self.dest / "titan-engineering" / ".." / "titan-verify" / "scripts" / "artifacts.py"), "--help"],
        ]
        for cmd in checks:
            res = subprocess.run(cmd, capture_output=True, text=True, cwd=scratch, env=env)
            self.assertEqual(res.returncode, 0, f"{cmd[-3:]}: {res.stderr}")
        res = subprocess.run([PY, "-I", str(self.dest / "titan-flux" / "scripts" / "compact_output.py"), "-"],
                             input="ok\n" * 3, capture_output=True, text=True, cwd=scratch, env=env)
        self.assertEqual(res.returncode, 0, res.stderr)

    def test_repeated_install_changes_nothing(self):
        self.inst("install", "--apply")
        before = {f: (self.dest / f).read_bytes() for f in self.files()}
        rc, out, _ = self.inst("install", "--apply")
        self.assertEqual(rc, 0)
        self.assertRegex(out, r"\d+ unchanged")
        self.assertNotIn("create", out.split("Changes:")[1].splitlines()[0])
        self.assertEqual(before, {f: (self.dest / f).read_bytes() for f in self.files()})

    def test_standalone_install_of_one_skill(self):
        rc, out, err = self.inst("install", "--apply", "--skills", "titan-design")
        self.assertEqual(rc, 0, err)
        self.assertEqual(sorted({f.split("/")[0] for f in self.files()} - {cl.MANIFEST_NAME}), ["titan-design"])
        rc, out, _ = run_cli(doctor.main, ["check", *self.args])
        self.assertEqual(rc, 0, out)

    def test_unrelated_user_skills_are_never_touched(self):
        mine = self.dest / "my-own-skill"
        mine.mkdir(parents=True)
        (mine / "SKILL.md").write_text("---\nname: my-own-skill\ndescription: mine\n---\nhi\n")
        (self.dest / "notes.txt").write_text("keep me")
        self.inst("install", "--apply")
        self.inst("update", "--apply")
        self.inst("uninstall", "--apply")
        self.assertEqual((mine / "SKILL.md").read_text().splitlines()[1], "name: my-own-skill")
        self.assertEqual((self.dest / "notes.txt").read_text(), "keep me")
        self.assertEqual(self.files(), ["my-own-skill/SKILL.md", "notes.txt"])

    def test_conflicting_skill_is_detected_and_left_alone_by_default(self):
        clash = self.dest / "titan-design"
        clash.mkdir(parents=True)
        (clash / "SKILL.md").write_text("MY OWN TITAN DESIGN")
        rc, out, err = self.inst("install", "--apply")
        self.assertEqual(rc, 3)
        self.assertIn("already present and not managed", out)
        self.assertEqual((clash / "SKILL.md").read_text(), "MY OWN TITAN DESIGN")
        self.assertEqual(self.files(), ["titan-design/SKILL.md"], "an aborted install writes nothing at all")
        rc, out, _ = self.inst("install", "--apply", "--on-conflict", "skip")
        self.assertEqual(rc, 0)
        self.assertEqual((clash / "SKILL.md").read_text(), "MY OWN TITAN DESIGN")
        manifest = json.loads((self.dest / cl.MANIFEST_NAME).read_text())
        self.assertNotIn("titan-design/SKILL.md", manifest["files"], "a skipped file is never claimed as managed")
        self.inst("uninstall", "--apply")
        self.assertEqual((clash / "SKILL.md").read_text(), "MY OWN TITAN DESIGN")

    def test_overwrite_conflict_makes_a_backup(self):
        clash = self.dest / "titan-design"
        clash.mkdir(parents=True)
        (clash / "SKILL.md").write_text("MINE")
        rc, _, err = self.inst("install", "--apply", "--on-conflict", "overwrite")
        self.assertEqual(rc, 0, err)
        self.assertEqual((clash / "SKILL.md.groktitan-bak").read_text(), "MINE")
        self.assertNotEqual((clash / "SKILL.md").read_text(), "MINE")

    def test_modified_managed_file_is_preserved_on_update_and_uninstall(self):
        self.inst("install", "--apply")
        target = self.dest / "titan-flux" / "SKILL.md"
        target.write_text(target.read_text() + "\nMY EDIT\n")
        rc, out, _ = self.inst("update", "--apply")
        self.assertEqual(rc, 3, "a locally modified managed file is a conflict, never silently replaced")
        self.assertIn("MY EDIT", target.read_text())
        rc, out, _ = self.inst("uninstall", "--apply")
        self.assertIn("MY EDIT", target.read_text())
        self.assertIn("titan-flux/SKILL.md", out)
        self.assertEqual([f for f in self.files() if not f.startswith(".groktitan")], ["titan-flux/SKILL.md"])

    def test_update_from_an_earlier_version(self):
        source, version, names, _ = install.load_source(None, None, False)
        old = dict(source)
        old["titan-flux/references/old-only.md"] = b"obsolete file\n"
        old["titan-flux/SKILL.md"] = old["titan-flux/SKILL.md"] + b"\nold wording\n"
        new_gone = old.pop("titan-product/references/brief.md")                    # file only the new version has
        dest = self.dest
        plan = install.plan_install("install", dest, old, "0.5.0", names, None, None, "abort", "agents-project")
        install.apply_install(plan, old, None, "abort")
        manifest = install.load_manifest(dest)
        self.assertEqual(manifest["version"], "0.5.0")
        rc, out, _ = self.inst("update", "--apply")
        self.assertEqual(rc, 0, out)
        self.assertIn("1 replace", out)
        self.assertIn("1 remove", out)
        self.assertIn("1 create", out)
        self.assertFalse((dest / "titan-flux" / "references" / "old-only.md").exists())
        self.assertEqual((dest / "titan-product" / "references" / "brief.md").read_bytes(), new_gone)
        self.assertEqual(install.load_manifest(dest)["version"], version)
        self.assertEqual(self.inst("verify")[0], 0)

    def test_downgrade_is_refused_without_a_flag(self):
        self.inst("install", "--apply")
        mpath = self.dest / cl.MANIFEST_NAME
        m = json.loads(mpath.read_text())
        m["version"] = "9.0.0"
        mpath.write_text(json.dumps(m))
        rc, _, err = self.inst("update", "--apply")
        self.assertEqual(rc, 1)
        self.assertIn("newer", err)

    def test_missing_managed_file_is_restored_by_update(self):
        self.inst("install", "--apply")
        (self.dest / "titan-verify" / "SKILL.md").unlink()
        rc, out, _ = self.inst("verify")
        self.assertEqual(rc, 3)
        self.assertIn("missing: titan-verify/SKILL.md", out)
        rc, out, _ = self.inst("update", "--apply")
        self.assertEqual(rc, 0)
        self.assertTrue((self.dest / "titan-verify" / "SKILL.md").is_file())

    def test_corrupted_manifest_is_a_clear_error_and_changes_nothing(self):
        self.inst("install", "--apply")
        (self.dest / cl.MANIFEST_NAME).write_text("{ not json")
        before = self.files()
        for cmd in ("update", "uninstall", "verify"):
            rc, _, err = self.inst(cmd, "--apply") if cmd != "verify" else self.inst(cmd)
            self.assertEqual(rc, 1, cmd)
            self.assertIn("corrupted", err)
        self.assertEqual(before, self.files())

    def test_manifest_with_path_traversal_is_rejected(self):
        self.dest.mkdir(parents=True)
        outside = self.base / "victim.txt"
        outside.write_text("do not delete")
        (self.dest / cl.MANIFEST_NAME).write_text(json.dumps(
            {"schema": "groktitan-install/1", "version": "0.1", "skills": [], "files": {"../../../victim.txt": cl.sha256_file(outside)}}))
        rc, _, err = self.inst("uninstall", "--apply")
        self.assertEqual(rc, 1)
        self.assertEqual(outside.read_text(), "do not delete")

    @skip_without_symlinks

    def test_symlink_inside_destination_is_not_followed(self):
        self.dest.mkdir(parents=True)
        outside = self.base / "outside"
        outside.mkdir()
        os.symlink(outside, self.dest / "titan-design")
        rc, out, err = self.inst("install", "--apply", "--on-conflict", "overwrite")
        self.assertNotEqual(rc, 0)
        self.assertEqual(list(outside.iterdir()), [], "nothing may be written through the link")

    def test_failure_midway_rolls_back(self):
        real = install.atomic_write
        calls = {"n": 0}

        def flaky(path, data):
            calls["n"] += 1
            if calls["n"] == 12:
                raise PermissionError("simulated read-only filesystem")
            return real(path, data)

        with mock.patch.object(install, "atomic_write", flaky):
            rc, _, err = self.inst("install", "--apply")
        self.assertEqual(rc, 1)
        self.assertIn("rolled back", err)
        self.assertEqual(self.files(), [])

    def test_interrupted_install_can_be_finished(self):
        real = install.atomic_write
        calls = {"n": 0}

        def crash(path, data):
            calls["n"] += 1
            if calls["n"] == 8:
                raise KeyboardInterrupt
            return real(path, data)

        with mock.patch.object(install, "atomic_write", crash):
            with self.assertRaises(KeyboardInterrupt):
                self.inst("install", "--apply")
        self.assertTrue((self.dest / cl.JOURNAL_NAME).exists(), "an interrupted run leaves a journal")
        rc, out, _ = run_cli(doctor.main, ["check", *self.args])
        self.assertIn("did not finish", out)
        rc, out, err = self.inst("install", "--apply")
        self.assertEqual(rc, 0, out + err)
        self.assertFalse((self.dest / cl.JOURNAL_NAME).exists())
        self.assertEqual(self.inst("verify")[0], 0)

    def test_destination_that_is_a_file_is_an_error(self):
        (self.project / ".agents").mkdir()
        (self.project / ".agents" / "skills").write_text("i am a file")
        rc, _, err = self.inst("install", "--apply")
        self.assertEqual(rc, 1)
        self.assertTrue(err)

    def test_bad_destinations_are_refused(self):
        for dest in ("/", str(Path.home()), "/x"):
            rc, _, err = run_cli(install.main, ["plan", "--dest", dest])
            self.assertEqual(rc, 1, dest)
        rc, _, err = run_cli(install.main, ["plan", "--scope", "agents-project"])
        self.assertEqual(rc, 1)
        self.assertIn("--project", err)
        rc, _, err = run_cli(install.main, ["plan"])
        self.assertEqual(rc, 1)

    def test_user_scopes_use_the_given_home_not_the_real_one(self):
        fake_home = self.base / "home"
        fake_home.mkdir()
        for scope, expect in (("agents-user", ".agents/skills"), ("cursor-user", ".cursor/skills"), ("terminal-user", ".grok/skills"),
                              ("claude-user", ".claude/skills")):
            rc, out, _ = run_cli(install.main, ["plan", "--scope", scope, "--home", str(fake_home)])
            self.assertEqual(rc, 0)
            self.assertIn((fake_home / expect).as_posix(), out.replace("\\", "/"))
        with mock.patch.dict(os.environ, {"GROK_HOME": str(self.base / "gh")}):
            _, out, _ = run_cli(install.main, ["plan", "--scope", "terminal-user"])
            self.assertIn(str(self.base / "gh" / "skills"), out)

    def test_install_from_a_built_package_and_rejects_a_tampered_one(self):
        pkg = build_to(self.base, "skills")
        rc, _, err = self.inst("install", "--apply", "--from", str(pkg))
        self.assertEqual(rc, 0, err)
        self.inst("uninstall", "--apply")
        (pkg / "skills" / "titan-core" / "SKILL.md").write_text("tampered")
        rc, _, err = self.inst("install", "--apply", "--from", str(pkg))
        self.assertEqual(rc, 1)
        self.assertIn("invalid", err)
        self.assertEqual(self.files(), [])

    def test_marketplace_package_cannot_be_installed_into_a_skills_folder(self):
        pkg = build_to(self.base, "marketplace")
        rc, _, err = self.inst("install", "--apply", "--from", str(pkg))
        self.assertEqual(rc, 1)

    def test_uninstall_removes_only_managed_files_and_prunes_empty_dirs(self):
        self.inst("install", "--apply")
        (self.dest / "titan-flux" / "my-notes.md").write_text("user file in a managed folder")
        rc, out, _ = self.inst("uninstall", "--apply")
        self.assertEqual(rc, 0)
        self.assertEqual(self.files(), ["titan-flux/my-notes.md"])
        self.assertFalse((self.dest / "titan-core").exists(), "emptied folders are pruned")
        self.assertFalse((self.dest / cl.MANIFEST_NAME).exists())

    def test_no_shell_or_config_files_are_touched(self):
        fake_home = self.base / "home"
        fake_home.mkdir()
        for name in (".bashrc", ".zshrc", ".profile"):
            (fake_home / name).write_text("# mine")
        (fake_home / ".grok").mkdir()
        (fake_home / ".grok" / "config.toml").write_text("[ui]\ntheme='x'\n")
        before = {p: p.read_bytes() for p in fake_home.rglob("*") if p.is_file()}
        run_cli(install.main, ["install", "--scope", "agents-user", "--home", str(fake_home), "--apply"])
        run_cli(install.main, ["install", "--scope", "terminal-user", "--home", str(fake_home), "--apply"])
        after = {p: p.read_bytes() for p in fake_home.rglob("*") if p.is_file()}
        for p, data in before.items():
            self.assertEqual(after[p], data, p)
        added = {p.relative_to(fake_home).parts[0] + "/" + p.relative_to(fake_home).parts[1] for p in after if p not in before}
        self.assertEqual(added, {".agents/skills", ".grok/skills"})


class Doctor(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.base = Path(self._t.name)
        self.project = self.base / "p"
        self.project.mkdir()
        self.args = ["check", "--scope", "agents-project", "--project", str(self.project)]
        run_cli(install.main, ["install", "--scope", "agents-project", "--project", str(self.project), "--apply"])
        self.dest = self.project / ".agents" / "skills"

    def tearDown(self):
        self._t.cleanup()

    def test_healthy_install_reaches_static_and_documentation_but_not_live(self):
        rc, out, _ = run_cli(doctor.main, [*self.args, "--json"])
        doc = json.loads(out)
        self.assertEqual(rc, 0)
        lv = doc["levels"]
        self.assertEqual(lv["STATICALLY_VALID"], "reached")
        self.assertTrue(lv["DOCUMENTATION_SUPPORTED"].startswith("reached"))
        self.assertEqual(lv["HOST_DISCOVERED"], "not established")
        self.assertEqual(lv["LIVE_VERIFIED"], "not established")

    def test_missing_script_breaks_reference_and_is_reported(self):
        (self.dest / "titan-verify" / "scripts" / "artifacts.py").unlink()
        rc, out, _ = run_cli(doctor.main, self.args)
        self.assertEqual(rc, 3)
        self.assertIn("does not exist", out)
        self.assertIn("missing:", out)

    def test_missing_optional_sibling_is_informational(self):
        import shutil
        shutil.rmtree(self.dest / "titan-verify")
        rc, out, _ = run_cli(doctor.main, [*self.args, "--json"])
        codes = {f["code"] for f in json.loads(out)["findings"]}
        self.assertIn("optional-helper-absent", codes)

    def test_duplicate_installs_are_flagged(self):
        other = self.base / "other"
        (other / "titan-design").mkdir(parents=True)
        (other / "titan-design" / "SKILL.md").write_text("---\nname: titan-design\ndescription: d\n---\nx\n")
        rc, out, _ = run_cli(doctor.main, [*self.args, "--also", str(other), "--json"])
        self.assertIn("duplicate-skill", {f["code"] for f in json.loads(out)["findings"]})

    def test_wrong_name_and_broken_frontmatter_are_errors(self):
        (self.dest / "titan-flux" / "SKILL.md").write_text("no frontmatter at all")
        rc, out, _ = run_cli(doctor.main, self.args)
        self.assertEqual(rc, 3)

    def test_evidence_file_is_reported_as_claimed_never_as_checked(self):
        ev = self.base / "ev.json"
        ev.write_text(json.dumps({"schema": "groktitan-evidence/1", "level": "host_discovered", "surface": "Terminal UI",
                                  "host_version": "x", "date": "2026-01-01", "method": "grok inspect", "summary": "listed"}))
        rc, out, _ = run_cli(doctor.main, [*self.args, "--evidence", str(ev), "--json"])
        lv = json.loads(out)["levels"]
        self.assertIn("claimed by an evidence file", lv["HOST_DISCOVERED"])
        self.assertIn("not independently checked", lv["HOST_DISCOVERED"])
        self.assertEqual(lv["LIVE_VERIFIED"], "not established")
        bad = self.base / "bad.json"
        bad.write_text('{"level": "live_verified"}')
        rc, out, _ = run_cli(doctor.main, [*self.args, "--evidence", str(bad)])
        self.assertEqual(rc, 3)

    def test_doctor_does_not_print_environment_values(self):
        with mock.patch.dict(os.environ, {"XAI_API_KEY": "sk-test-SHOULD-NEVER-APPEAR"}):
            _, out, err = run_cli(doctor.main, self.args)
        self.assertNotIn("SHOULD-NEVER-APPEAR", out + err)

    def test_bundle_mode_checks_a_built_package(self):
        pkg = build_to(self.base, "native-plugin")
        rc, out, _ = run_cli(doctor.main, ["check", "--bundle", str(pkg)])
        self.assertEqual(rc, 0, out)
        (pkg / "README.md").write_text("edited")
        rc, out, _ = run_cli(doctor.main, ["check", "--bundle", str(pkg)])
        self.assertEqual(rc, 3)

    def test_missing_destination_is_an_actionable_error(self):
        rc, out, _ = run_cli(doctor.main, ["check", "--dest", str(self.base / "nothing" / "here")])
        self.assertEqual(rc, 3)
        self.assertIn("does not exist", out)


class BotKit(unittest.TestCase):
    def test_every_module_is_valid_self_contained_and_short(self):
        mods = package.load_bot_modules()
        self.assertGreaterEqual(len(mods), 5)
        for m in mods:
            errs, _ = package.validate_bot_module(m, cl.SKILLS_DIR)
            self.assertEqual(errs, [], m["id"])
            self.assertTrue(any("approv" in a.lower() for a in m["approvals"]))

    def test_modules_have_no_file_or_script_references(self):
        for m in package.load_bot_modules():
            text = package.render_bot_module(m)
            for bad in ("SKILL.md", "scripts/", "references/", ".py", "../"):
                self.assertNotIn(bad, text, m["id"])

    def test_validator_rejects_invented_capabilities(self):
        good = dict(package.load_bot_modules()[0])
        bad = dict(good, procedure=good["procedure"] + ["Run python scripts/artifacts.py on the result."])
        self.assertTrue(package.validate_bot_module(bad)[0])
        bad2 = dict(good, approvals=["Nothing is required from the user."])
        self.assertTrue(package.validate_bot_module(bad2)[0])
        bad3 = dict(good, limitations=["This is live-verified on Grok Bot."])
        self.assertTrue(package.validate_bot_module(bad3)[0])
        bad4 = dict(good)
        del bad4["stop_conditions"]
        self.assertTrue(package.validate_bot_module(bad4)[0])

    def test_stale_source_is_a_warning_not_a_failure(self):
        first = package.load_bot_modules()[0]
        m = dict(first, source_sha256={first["derived_from"][0]: "0" * 64})
        errs, warns = package.validate_bot_module(m, cl.SKILLS_DIR)
        self.assertEqual(errs, [])
        self.assertTrue(warns)

    def test_kit_builds_with_handoff_and_no_scripts(self):
        with tempfile.TemporaryDirectory() as t:
            out = build_to(Path(t), "bot-kit")
            self.assertTrue((out / "handoff-template.md").is_file())
            self.assertFalse(list(out.rglob("*.py")))
            readme = (out / "README.md").read_text().lower()
            self.assertIn("nothing here installs anything", readme)
            self.assertIn("not tested in a live grok bot", readme)

    def test_handoff_template_has_all_required_sections(self):
        text = BOT_HANDOFF = (ROOT / "adapters" / "grok-bot" / "handoff-template.md").read_text()
        for h in ("Product brief", "Design direction", "Functional requirements", "Architecture constraints",
                  "Acceptance contract", "Verification expectations"):
            self.assertIn(h, text)


class CompatibilityData(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "distribution" / "compat.json").read_text())

    def test_every_cell_has_a_valid_status_note_and_known_source(self):
        for row in self.data["rows"]:
            for col, _ in compat_matrix.COLS:
                cell = row[col]
                self.assertIn(cell["status"], self.data["statuses"], row["id"])
                self.assertTrue(cell["note"], row["id"])
                self.assertIn(cell["source"], self.data["sources"], row["id"])

    def test_nothing_is_marked_live_verified_without_evidence(self):
        for row in self.data["rows"]:
            for col, _ in compat_matrix.COLS:
                self.assertNotEqual(row[col]["status"], "LIVE_VERIFIED",
                                    f"{row['id']}/{col}: no live Grok run has been made")

    def test_static_cells_cite_this_repository_tests_only(self):
        for row in self.data["rows"]:
            for col, _ in compat_matrix.COLS:
                if row[col]["status"] == "STATIC":
                    self.assertEqual(row[col]["source"], "repo-tests")

    def test_published_matrix_matches_the_data(self):
        text = (ROOT / "docs" / "compatibility-matrix.md").read_text(encoding="utf-8")
        self.assertEqual(compat_matrix.current_block(text), compat_matrix.render(self.data))

    def test_scopes_cover_every_installer_scope(self):
        self.assertEqual(sorted(self.data["scopes"]), sorted(install.SCOPES))


class Safety(unittest.TestCase):
    def test_new_tools_make_no_network_calls_and_run_no_subprocesses(self):
        banned = re.compile(r"\b(import (socket|urllib|http|ftplib|smtplib|requests|subprocess|ssl)|from (socket|urllib|http|subprocess)\b|os\.system|os\.popen|eval\(|exec\()")
        for name in NEW_TOOLS:
            text = (ROOT / "tools" / name).read_text(encoding="utf-8")
            code = "\n".join(l for l in text.splitlines() if not l.strip().startswith("#"))
            self.assertIsNone(banned.search(code), name)

    def test_new_tools_do_not_read_credentials_or_search_home(self):
        for name in NEW_TOOLS:
            text = (ROOT / "tools" / name).read_text(encoding="utf-8")
            for bad in ("API_KEY", "TOKEN", "rglob(\"*\")  # home", "expanduser(\"~\")", "os.environ.copy", "os.environ)"):
                self.assertNotIn(bad, text, f"{name}: {bad}")
        text = (ROOT / "tools" / "install.py").read_text()
        self.assertEqual(sorted(set(re.findall(r'os\.environ\w*[\[.](?:get\()?"(\w+)"', text))), ["GROK_HOME"])

    def test_new_tools_use_only_the_standard_library(self):
        stdlib = set(sys.stdlib_module_names) | {"connect_lib", "package", "install", "doctor", "validate_skills", "compat_matrix"}
        for name in NEW_TOOLS:
            tree_imports = re.findall(r"^\s*(?:import|from)\s+([A-Za-z_][\w]*)", (ROOT / "tools" / name).read_text(), re.M)
            for mod in set(tree_imports):
                self.assertIn(mod, stdlib, f"{name} imports {mod}")

    def test_cli_help_works_without_side_effects(self):
        for name in ("package.py", "install.py", "doctor.py", "compat_matrix.py"):
            res = subprocess.run([PY, "-I", str(ROOT / "tools" / name), "--help"], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, name)


if __name__ == "__main__":
    unittest.main()
