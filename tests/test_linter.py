from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from skill_lint.cli import main
from skill_lint.linter import lint_directory, lint_text


class TestSkillLint(unittest.TestCase):
    def test_valid_skill_md(self) -> None:
        content = "---\nname: my-skill\ndescription: A helpful skill for testing Python projects.\n---\n\n# Usage\nRun pytest.\n"
        report = lint_text(content, path="SKILL.md")
        self.assertTrue(report.ok)
        self.assertEqual(report.warning_count, 0)

    def test_missing_frontmatter_in_skill_md(self) -> None:
        report = lint_text("# Just markdown", path="SKILL.md")
        self.assertFalse(report.ok)
        self.assertEqual(report.findings[0].code, "MISSING_FRONTMATTER")

    def test_detects_secret_and_broken_link(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / "SKILL.md"
            skill.write_text(
                "---\nname: test\ndescription: Valid description for skill testing.\n---\n"
                "See [missing](scripts/nope.py).\n"
                "Key: sk-proj-1234567890abcdef1234567890abcdef\n",
                encoding="utf-8",
            )
            reports = lint_directory(root)
            self.assertEqual(len(reports), 1)
            codes = {f.code for f in reports[0].findings}
            self.assertIn("HARDCODED_SECRET", codes)
            self.assertIn("BROKEN_RELATIVE_LINK", codes)
            self.assertFalse(reports[0].ok)

    def test_cli_exit_code(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            agents = Path(tmp) / "AGENTS.md"
            agents.write_text("# Agents\nKeep functions small.\n", encoding="utf-8")
            self.assertEqual(main([str(agents)]), 0)


if __name__ == "__main__":
    unittest.main()
