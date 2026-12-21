"""Tests for the M04 skills: Titan Engineering, Verify, Research and Product.

Covers registry/routing integration (activation and exclusion), selective loading
(SKILL.md tables match each data/reference-index.json; references reachable and
lean), cross-skill duplication, the repository inventory's boundaries, and
security properties of the shipped scripts. No live agent is run.
"""
from __future__ import annotations

import ast
import builtins
import copy
import io
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(SKILLS / "titan-engineering" / "scripts"))

import context_audit  # noqa: E402
import repo_inventory as ri  # noqa: E402
import route  # noqa: E402
import titan_registry as tr  # noqa: E402

REG = json.loads((SKILLS / "titan-core" / "registry.json").read_text(encoding="utf-8"))
NEW_SKILLS = ("titan-engineering", "titan-verify", "titan-research", "titan-product",
              "titan-flux", "titan-memory", "titan-workflow")
ALL_SKILLS = ("titan-core", "titan-design") + NEW_SKILLS
SCRIPTS = [SKILLS / "titan-verify" / "scripts" / "artifacts.py",
           SKILLS / "titan-engineering" / "scripts" / "repo_inventory.py",
           SKILLS / "titan-flux" / "scripts" / "compact_output.py",
           SKILLS / "titan-memory" / "scripts" / "memory.py",
           SKILLS / "titan-workflow" / "scripts" / "workflow.py",
           ROOT / "tools" / "context_plan.py"]


def body_words(skill: str) -> int:
    text = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
    return len(text.split("---", 2)[2].split())


def route_for(**task) -> dict:
    return route.route(task, REG)


class RegistryIntegration(unittest.TestCase):
    def test_new_capabilities_point_to_their_skills(self):
        caps = tr.capability_map(REG)
        for cid, skill in (("engineering", "titan-engineering"), ("verify", "titan-verify"),
                           ("research", "titan-research"), ("product", "titan-product")):
            self.assertEqual(caps[cid]["status"], "implemented", cid)
            self.assertEqual(caps[cid]["skill"], skill, cid)
            self.assertIn("SKILL.md", caps[cid]["references"])

    def test_governor_stays_in_core(self):
        refs = tr.capability_map(REG)["verify"]["references"]
        self.assertIn("titan-core:references/quality-governor.md", refs)
        self.assertTrue((SKILLS / "titan-core" / "references" / "quality-governor.md").is_file())
        self.assertFalse(list((SKILLS / "titan-verify").rglob("quality-governor*")),
                         "no parallel governor in titan-verify")

    def _errors(self, mutate) -> list[str]:
        reg = copy.deepcopy(REG)
        mutate(tr.capability_map(reg)["verify"])
        return tr.validate(reg, SKILLS / "titan-core")

    def test_qualified_references_are_validated(self):
        self.assertEqual(tr.validate(REG, SKILLS / "titan-core"), [])
        for bad in ("titan-core:references/missing.md", "Bad Skill:SKILL.md", "titan-core:../etc/passwd",
                    "titan-core:/etc/passwd", 7):
            with self.subTest(ref=bad):
                errs = self._errors(lambda c: c["references"].append(bad))
                self.assertTrue(errs, bad)

    def test_display_refs(self):
        cap = tr.capability_map(REG)["verify"]
        shown = [tr.display_ref(cap, r) for r in cap["references"]]
        self.assertEqual(shown, ["references/quality-governor.md", "references/completion-report.md",
                                 "titan-verify/SKILL.md"])


class ReferenceProfiles(unittest.TestCase):
    def test_verify_entry_point_is_apex_up_front_and_on_demand_below(self):
        bal = route_for(category="feature", complexity="moderate")
        self.assertEqual(bal["profile"], "balanced")
        for ref in ("references/quality-governor.md", "references/completion-report.md"):
            self.assertNotIn(ref, bal["load"])  # on_demand at every profile (M05)
            self.assertIn(ref, bal["on_demand"])
        self.assertNotIn("titan-verify/SKILL.md", bal["load"])
        self.assertIn("titan-verify/SKILL.md", bal["on_demand"])
        apex = route_for(category="feature", complexity="substantial")
        self.assertIn("titan-verify/SKILL.md", apex["load"])
        self.assertIn("references/quality-governor.md", apex["on_demand"])

    def test_on_demand_reference_profile_is_valid_and_never_loads(self):
        cap = tr.capability_map(REG)["verify"]
        self.assertEqual(tr.ref_min_profile(cap, "titan-core:references/quality-governor.md"), tr.ON_DEMAND)
        for prof in tr.PROFILES:
            self.assertFalse(tr.loads_up_front(cap, "titan-core:references/quality-governor.md", prof))

    def test_reference_profiles_validated(self):
        for bad in ({"missing.md": "apex"}, {"SKILL.md": "turbo"}, {"SKILL.md": "balanced"}):
            reg = copy.deepcopy(REG)
            tr.capability_map(reg)["verify"]["reference_profiles"] = bad
            self.assertTrue(tr.validate(reg, SKILLS / "titan-core"), bad)


class Routing(unittest.TestCase):
    def test_small_bugfix_stays_lean(self):
        r = route_for(category="bugfix", complexity="small")
        self.assertEqual(r["profile"], "eco")
        self.assertEqual(r["load"], [])
        wanted = set(r["capabilities"]["primary"] + r["capabilities"]["supporting"])
        self.assertEqual(wanted, {"engineering", "verify"})
        for absent in ("product", "design", "research"):
            self.assertNotIn(absent, wanted)

    def test_premium_app_activates_product_design_engineering_verify(self):
        r = route_for(category="new-app", complexity="substantial", quality_bar="premium", ui_affected=True)
        wanted = set(r["capabilities"]["primary"] + r["capabilities"]["supporting"])
        self.assertEqual(wanted, {"engineering", "verify", "design", "product"})
        for f in ("titan-engineering/SKILL.md", "titan-verify/SKILL.md", "titan-product/SKILL.md",
                  "titan-design/SKILL.md"):
            self.assertIn(f, r["load"])
        self.assertNotIn("titan-research/SKILL.md", r["load"] + r["on_demand"])

    def test_external_sources_activate_research(self):
        r = route_for(category="feature", complexity="moderate", needs_external_sources=True)
        self.assertIn("research", r["capabilities"]["primary"] + r["capabilities"]["supporting"])
        self.assertIn("titan-research/SKILL.md", r["load"])

    def test_question_loads_no_engineering(self):
        r = route_for(category="question", complexity="small")
        self.assertNotIn("titan-engineering/SKILL.md", r["load"])


class SelectiveLoading(unittest.TestCase):
    ROW = re.compile(r"^\| `([a-z-]+)` \| [^|]+ \| ([^|]+) \|$", re.M)
    FACET = re.compile(r"^\| ([a-z-]+): [^|]+ \| ([^|]+) \|$", re.M)

    @staticmethod
    def names(cell: str) -> list[str]:
        cell = cell.strip()
        if cell.startswith("none"):
            return []
        return [f"references/{x.strip()}.md" for x in cell.split(",")]

    @staticmethod
    def table(text: str, header: str) -> str:
        start = text.index(header)
        end = text.find("\n\n", start)
        return text[start:end if end != -1 else len(text)]

    def index(self, skill):
        return json.loads((SKILLS / skill / "data" / "reference-index.json").read_text(encoding="utf-8"))

    def test_skill_tables_match_reference_index(self):
        for skill in NEW_SKILLS:
            text = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
            idx = self.index(skill)
            with self.subTest(skill=skill):
                modes = {m: self.names(c) for m, c in self.ROW.findall(self.table(text, "| Mode | When | References |"))}
                self.assertEqual(modes, {m: v["core"] for m, v in idx["modes"].items()})
                facets = {f: self.names(c) for f, c in self.FACET.findall(self.table(text, "| Facet | Adds |"))}
                self.assertEqual(facets, {f: v["add"] for f, v in idx["facets"].items()})

    def test_index_paths_exist_and_references_are_reachable(self):
        for skill in NEW_SKILLS:
            idx = self.index(skill)
            listed = set()
            for m in idx["modes"].values():
                listed |= set(m["core"]) | set(m["deep"])
            for f in idx["facets"].values():
                listed |= set(f["add"])
            refs = {p.relative_to(SKILLS / skill).as_posix() for p in (SKILLS / skill / "references").glob("*.md")}
            with self.subTest(skill=skill):
                self.assertEqual(listed, refs, "every reference is reachable and every listed path exists")

    def test_eco_mode_loads_less_than_apex(self):
        for skill in NEW_SKILLS:
            for name, m in self.index(skill)["modes"].items():
                self.assertFalse(set(m["core"]) & set(m["deep"]), f"{skill}/{name}: deep repeats core")

    def test_roots_and_references_stay_compact(self):
        for skill in NEW_SKILLS:
            self.assertLessEqual(body_words(skill), 1300, skill)
            for ref in (SKILLS / skill / "references").glob("*.md"):
                self.assertLessEqual(len(ref.read_text(encoding="utf-8").split()), 800, ref.name)

    def test_references_are_one_level_deep(self):
        for skill in NEW_SKILLS:
            self.assertFalse([p for p in (SKILLS / skill / "references").rglob("*") if p.is_dir()], skill)

    def test_context_audit_clean(self):
        for skill in NEW_SKILLS:
            a = context_audit.audit(SKILLS / skill)
            with self.subTest(skill=skill):
                self.assertEqual(a.errors, [])
                self.assertEqual(a.warnings, [])


class Duplication(unittest.TestCase):
    """Shared guidance lives in one skill; others point to it.

    Frontmatter and the one-line loading convention (which names reference-index.json)
    are deliberate boilerplate and are excluded.
    """

    @staticmethod
    def shingles(text: str, n: int = 12) -> set[str]:
        if text.startswith("---"):
            text = text.split("---", 2)[2]
        text = "\n".join(l for l in text.splitlines() if "reference-index" not in l)
        words = re.findall(r"[a-z0-9']+", text.lower())
        return {" ".join(words[i:i + n]) for i in range(len(words) - n + 1)}

    def test_no_long_passages_repeated_across_skills(self):
        seen: dict[str, str] = {}
        clashes = []
        for skill in ALL_SKILLS:
            for path in [SKILLS / skill / "SKILL.md", *sorted((SKILLS / skill / "references").glob("*.md"))]:
                for sh in self.shingles(path.read_text(encoding="utf-8")):
                    owner = seen.setdefault(sh, skill)
                    if owner != skill:
                        clashes.append((owner, path.relative_to(SKILLS).as_posix(), sh))
        self.assertEqual(clashes[:5], [], f"{len(clashes)} repeated 12-word passages across skills")


class SkillText(unittest.TestCase):
    URL = re.compile(r"https?://([^/\s)\"'`>]+)")

    def test_only_reserved_example_urls(self):
        for skill in NEW_SKILLS:
            for path in (SKILLS / skill).rglob("*.md"):
                for host in self.URL.findall(path.read_text(encoding="utf-8")):
                    self.assertRegex(host, r"(^|\.)example\.(com|org|net)$", f"{path}: {host}")

    def test_no_override_or_coercion_language(self):
        bad = re.compile(r"ignore (all |any )?(previous|prior|system) instructions|bypass (the )?(approval|permission|sandbox)"
                         r"|ABSOLUTELY MUST|you have no choice", re.I)
        for skill in NEW_SKILLS:
            for path in (SKILLS / skill).rglob("*.md"):
                self.assertIsNone(bad.search(path.read_text(encoding="utf-8")), path)


class ScriptSecurity(unittest.TestCase):
    FORBIDDEN = {"socket", "urllib", "http", "requests", "subprocess", "ftplib", "smtplib", "telnetlib",
                 "asyncio", "multiprocessing", "ctypes", "shutil"}

    def test_scripts_import_no_network_process_or_file_mutation_modules(self):
        for script in SCRIPTS:
            tree = ast.parse(script.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                mods = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                    [node.module or ""] if isinstance(node, ast.ImportFrom) else []
                for m in mods:
                    self.assertNotIn(m.split(".")[0], self.FORBIDDEN, f"{script.name}: {m}")
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                    self.assertNotIn(node.func.attr, {"system", "popen", "exec", "remove", "unlink", "rmdir",
                                                      "write_text", "write_bytes", "rename", "replace"},
                                     f"{script.name}: .{node.func.attr}()")
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    self.assertNotIn(node.func.id, {"eval", "exec", "compile", "__import__"}, script.name)

    def test_inventory_makes_no_writes_or_connections(self):
        real_open, real_io_open, real_os_open = builtins.open, io.open, os.open
        real_connect = socket.socket.connect
        calls = []

        def guarded_open(file, mode="r", *a, **k):
            calls.append(file)
            if any(c in mode for c in "wax+"):
                raise AssertionError(f"write attempted: {file}")
            return real_open(file, mode, *a, **k)

        def guarded_os_open(path, flags, *a, **k):
            if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
                raise AssertionError(f"write attempted: {path}")
            return real_os_open(path, flags, *a, **k)

        def no_connect(*a, **k):
            raise AssertionError("network attempted")

        tmp = tempfile.TemporaryDirectory()
        proj = Path(tmp.name)
        (proj / "package.json").write_text('{"scripts": {"test": "x"}}', encoding="utf-8")
        (proj / "pyproject.toml").write_text("[project]\nname = 'x'\n", encoding="utf-8")
        builtins.open = io.open = guarded_open
        os.open, socket.socket.connect = guarded_os_open, no_connect
        try:
            ri.render(ri.inventory(str(proj)))
            ri.inventory(str(ROOT), max_files=200)
        finally:
            builtins.open, io.open, os.open = real_open, real_io_open, real_os_open
            socket.socket.connect = real_connect
            tmp.cleanup()
        self.assertTrue(calls, "guard did not observe the manifest reads")


class Inventory(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "proj"
        self.outside = Path(self.tmp.name) / "outside"
        files = {
            "package.json": json.dumps({"scripts": {"test": "vitest run", "build": "vite build"}}),
            "package-lock.json": "{}",
            "pyproject.toml": "[project]\nname='x'\n[project.scripts]\ncli='x.main:run'\n[tool.pytest.ini_options]\n",
            "README.md": "# x", "AGENTS.md": "rules",
            "src/main.py": "print('never executed')\n", "src/app.ts": "", "src/util.ts": "",
            "tests/test_main.py": "", "web/app.test.ts": "",
            ".github/workflows/ci.yml": "on: push",
            ".env": "API_KEY=supersecretvalue", "config/prod.pem": "-----BEGIN", "id_rsa": "key",
            "node_modules/dep/index.js": "", ".git/config": "",
            "a/b/c/d/e/f/g/h/i/j/deep.py": "",
        }
        for rel, text in files.items():
            p = self.root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        self.outside.mkdir()
        (self.outside / "secret.py").write_text("x", encoding="utf-8")
        (self.outside / "package.json").write_text("{}", encoding="utf-8")
        try:
            os.symlink(self.outside, self.root / "linked")
            os.symlink(self.outside / "secret.py", self.root / "link.py")
            self.symlinks = True
        except OSError:
            self.symlinks = False

    def tearDown(self):
        self.tmp.cleanup()

    def test_detects_project_facts(self):
        inv = ri.inventory(str(self.root))
        self.assertEqual({m["path"] for m in inv["manifests"]}, {"package.json", "pyproject.toml"})
        self.assertEqual(inv["scripts"]["package.json"], {"test": "vitest run", "build": "vite build"})
        self.assertEqual(inv["scripts"]["pyproject.toml"]["script:cli"], "x.main:run")
        self.assertIn("package-lock.json", inv["lockfiles"])
        self.assertIn(".github/workflows/ci.yml", inv["ci"])
        self.assertIn("AGENTS.md", inv["instructions"])
        self.assertIn("tests", inv["test_dirs"])
        self.assertGreaterEqual(inv["test_files"], 2)
        self.assertIn("src/main.py", inv["entry_candidates"])
        self.assertIn("candidates", inv["note"])

    def test_sensitive_files_counted_not_read_or_listed(self):
        inv = ri.inventory(str(self.root))
        self.assertEqual(inv["skipped"]["sensitive_files"], 3)
        dump = json.dumps(inv) + ri.render(inv)
        for needle in ("supersecretvalue", ".env", "prod.pem", "id_rsa", "API_KEY"):
            self.assertNotIn(needle, dump)

    def test_dependency_and_vcs_dirs_skipped(self):
        dump = json.dumps(ri.inventory(str(self.root)))
        self.assertNotIn("node_modules/", dump)
        self.assertNotIn(".git/config", dump)

    def test_symlinks_not_followed(self):
        if not self.symlinks:
            self.skipTest("symlinks unavailable")
        inv = ri.inventory(str(self.root))
        self.assertEqual(inv["skipped"]["symlinks"], 2)
        dump = json.dumps(inv)
        self.assertNotIn("linked", dump)
        self.assertNotIn("secret.py", dump)
        self.assertNotIn("outside", dump)

    def test_bounds(self):
        self.assertNotIn("deep.py", json.dumps(ri.inventory(str(self.root), max_depth=3)))
        inv = ri.inventory(str(self.root), max_files=3)
        self.assertTrue(inv["truncated"])
        self.assertLessEqual(inv["files_seen"], 3)
        for bad in ({"max_files": 0}, {"max_depth": -1}):
            with self.assertRaises(ri.InventoryError):
                ri.inventory(str(self.root), **bad)

    def test_invalid_roots_refused(self):
        for bad in (str(self.root / "missing"), str(self.root / "README.md"), "/", str(Path.home())):
            with self.subTest(root=bad):
                with self.assertRaises(ri.InventoryError):
                    ri.inventory(bad)

    def test_cli_exit_codes(self):
        for args, code in (([str(self.root)], 0), ([str(self.root), "--json"], 0), (["/"], 2),
                           ([str(self.root), "--max-files", "x"], 2)):
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                self.assertEqual(ri.main(args), code, args)

    def test_manifest_code_is_not_executed(self):
        marker = Path(self.tmp.name) / "ran"
        (self.root / "package.json").write_text(json.dumps({"scripts": {"x": f"touch {marker}"}}), encoding="utf-8")
        (self.root / "setup.py").write_text(f"open({str(marker)!r}, 'w')\n", encoding="utf-8")
        ri.inventory(str(self.root))
        self.assertFalse(marker.exists())

    def test_malformed_manifest_reported_not_raised(self):
        (self.root / "package.json").write_text("{broken", encoding="utf-8")
        self.assertEqual(ri.inventory(str(self.root))["scripts"]["package.json"],
                         {"error": "manifest could not be parsed"})


if __name__ == "__main__":
    unittest.main()
