"""Tests for tools/skillcost.py (standard library unittest).

Run: python3 -m unittest tests.test_skillcost -v
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import skillcost as sc  # noqa: E402

GOOD = """---
name: {name}
description: Does a thing. Use when the user asks for the thing.
---
# {name}

Read [details](references/details.md) first.
"""


def make_skill(root: Path, name: str, text: str | None = None, files: dict[str, str] | None = None) -> Path:
    d = root / name
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text(text if text is not None else GOOD.format(name=name), encoding="utf-8")
    for rel, content in (files or {}).items():
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / rel).write_text(content, encoding="utf-8")
    return d


class Frontmatter(unittest.TestCase):
    def test_scalars_quotes_and_blocks(self):
        meta, body = sc.parse_frontmatter('---\nname: a\ndescription: "Say hi"\nx: >\n  one\n  two\n---\nbody here')
        self.assertEqual(meta["name"], "a")
        self.assertEqual(meta["description"], "Say hi")
        self.assertEqual(meta["x"], "one two")
        self.assertEqual(body, "body here")

    def test_missing_or_unclosed_frontmatter_raises(self):
        for text in ("no frontmatter", "---\nname: a\n"):
            with self.assertRaises(sc.FrontmatterError):
                sc.parse_frontmatter(text)

    def test_bom_is_tolerated(self):
        meta, _ = sc.parse_frontmatter("\ufeff---\nname: a\n---\n")
        self.assertEqual(meta["name"], "a")


class Estimate(unittest.TestCase):
    def test_characters_over_four(self):
        self.assertEqual(sc.est_tokens("a" * 400), 100)
        self.assertEqual(sc.est_tokens(""), 0)

    def test_output_says_estimate(self):
        self.assertIn("estimate", sc.ESTIMATE_NOTE)
        with tempfile.TemporaryDirectory() as tmp:
            make_skill(Path(tmp), "a", files={"references/details.md": "x"})
            text = sc.render_text(sc.audit_roots([Path(tmp)], 2000), 2000, None)
            md = sc.render_markdown(sc.audit_roots([Path(tmp)], 2000), 2000, None)
        self.assertIn("estimated", text)
        self.assertIn("estimates", md)


class Audit(unittest.TestCase):
    def test_costs_and_linked_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_skill(root, "a", files={"references/details.md": "y" * 800})
            (cost,) = sc.audit_roots([root], 2000)
        self.assertEqual(cost.name, "a")
        self.assertEqual(cost.linked_tokens, 200)
        self.assertEqual(cost.linked_files, 1)
        self.assertEqual(cost.activation_tokens, cost.description_tokens + cost.body_tokens)
        self.assertEqual(cost.errors, [])

    def test_broken_reference_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_skill(Path(tmp), "a")  # links references/details.md which is absent
            (cost,) = sc.audit_roots([Path(tmp)], 2000)
        self.assertTrue(any("broken reference references/details.md" in e for e in cost.errors))

    def test_urls_anchors_images_and_code_fences_are_not_references(self):
        body = ("---\nname: a\ndescription: d\n---\n[web](https://x.test/a.md) [top](#top) ![img](missing.png)\n"
                "```\n[fenced](nope.md)\n```\n[mail](mailto:a@b.test) [ph](url) [ph2](<name>.md) [glob](refs/*.md)\n")
        with tempfile.TemporaryDirectory() as tmp:
            make_skill(Path(tmp), "a", body)
            (cost,) = sc.audit_roots([Path(tmp)], 2000)
        self.assertEqual(cost.errors, [])

    def test_backticked_paths_are_checked(self):
        body = "---\nname: a\ndescription: d\n---\nRun `scripts/run.py` then read `references/x.md`.\n"
        with tempfile.TemporaryDirectory() as tmp:
            make_skill(Path(tmp), "a", body, files={"scripts/run.py": "print(1)"})
            (cost,) = sc.audit_roots([Path(tmp)], 2000)
        self.assertEqual([e for e in cost.errors], ["broken reference references/x.md"])

    def test_reference_outside_the_skill_is_a_warning_and_never_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "secret.md").write_text("s" * 4000, encoding="utf-8")
            make_skill(root, "a", "---\nname: a\ndescription: d\n---\n[x](../secret.md)\n")
            (cost,) = sc.audit_roots([root], 2000)
        self.assertEqual(cost.linked_tokens, 0)
        self.assertTrue(any("leaves the skill folder" in w for w in cost.warnings))

    def test_frontmatter_problems(self):
        cases = {
            "no frontmatter at all": "frontmatter:",
            "---\ndescription: d\n---\nbody": "missing name",
            "---\nname: a\n---\nbody": "missing description",
            "---\nname: " + "a" * 70 + "\ndescription: d\n---\n": "spec limit 64",
            "---\nname: a\ndescription: " + "d" * 1100 + "\n---\n": "spec limit 1024",
        }
        for text, expected in cases.items():
            with self.subTest(expected=expected), tempfile.TemporaryDirectory() as tmp:
                make_skill(Path(tmp), "a", text)
                (cost,) = sc.audit_roots([Path(tmp)], 2000)
            self.assertTrue(any(expected in e for e in cost.errors), cost.errors)

    def test_name_mismatch_is_a_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_skill(Path(tmp), "folder", GOOD.format(name="other"))
            (cost,) = sc.audit_roots([Path(tmp)], 2000)
        self.assertTrue(any("differs from folder" in w for w in cost.warnings))

    def test_word_budget(self):
        text = "---\nname: a\ndescription: d\n---\n" + "word " * 50
        with tempfile.TemporaryDirectory() as tmp:
            make_skill(Path(tmp), "a", text)
            (low,) = sc.audit_roots([Path(tmp)], 10)
            (high,) = sc.audit_roots([Path(tmp)], 100)
        self.assertTrue(low.over_budget)
        self.assertFalse(high.over_budget)

    def test_ranked_by_activation_cost(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_skill(root, "small", "---\nname: small\ndescription: d\n---\nx")
            make_skill(root, "big", "---\nname: big\ndescription: d\n---\n" + "x" * 4000)
            names = [c.name for c in sc.ranked(sc.audit_roots([root], 2000))]
        self.assertEqual(names, ["big", "small"])

    def test_discovery_skips_hidden_vcs_and_dependency_folders(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_skill(root / "node_modules" / "x", "skip")
            make_skill(root / ".git" / "x", "skip2")
            make_skill(root / "nested" / "deep", "keep")
            make_skill(root / ".github" / "skills", "github-folder")  # a common location: not skipped
            found = sorted(p.name for p in sc.discover(root))
        self.assertEqual(found, ["github-folder", "keep"])

    def test_symlinked_reference_is_not_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outside = root / "outside.md"
            outside.write_text("z" * 4000, encoding="utf-8")
            d = make_skill(root / "skills", "a", "---\nname: a\ndescription: d\n---\n[l](link.md)\n")
            try:
                (d / "link.md").symlink_to(outside)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks unavailable on this platform")
            (cost,) = sc.audit_roots([root / "skills"], 2000)
        self.assertEqual(cost.linked_tokens, 0)


class Cli(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "skillcost.py"), *args],
                              capture_output=True, text=True, encoding="utf-8")

    def test_json_markdown_and_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_skill(Path(tmp), "a", files={"references/details.md": "hello"})
            data = json.loads(self.run_cli(tmp, "--json").stdout)
            md = self.run_cli(tmp, "--markdown").stdout
            text = self.run_cli(tmp, "--top", "1").stdout
        self.assertEqual(data["summary"]["skills"], 1)
        self.assertIn("estimated", data["summary"]["note"])
        self.assertIn("| Skill |", md)
        self.assertIn("skillcost", text)

    def test_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_skill(Path(tmp), "a")  # broken reference
            self.assertEqual(self.run_cli(tmp).returncode, 0)
            self.assertEqual(self.run_cli(tmp, "--fail-on", "error").returncode, 1)
        self.assertEqual(self.run_cli(str(ROOT / "no-such-dir")).returncode, 2)
        with tempfile.TemporaryDirectory() as empty:
            self.assertEqual(self.run_cli(empty).returncode, 2)

    def test_runs_on_the_shipped_skills(self):
        data = json.loads(self.run_cli(str(ROOT / "skills"), "--json").stdout)
        self.assertGreaterEqual(data["summary"]["skills"], 9)
        self.assertEqual(data["summary"]["over_word_budget"], 0)

    def test_tool_stays_local_and_standalone(self):
        src = (ROOT / "tools" / "skillcost.py").read_text(encoding="utf-8")
        for banned in ("import socket", "urllib", "http.client", "subprocess", "os.system", "import requests", "eval(", "exec("):
            self.assertNotIn(banned, src)
        imports = {l.split()[1].split(".")[0] for l in src.splitlines() if l.startswith(("import ", "from ")) and "__future__" not in l}
        self.assertTrue(imports <= set(sys.stdlib_module_names), imports)


if __name__ == "__main__":
    unittest.main()
