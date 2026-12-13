from __future__ import annotations

import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sfdpo_test_design_mcp.cli import main
from sfdpo_test_design_mcp.prompts import render_test_analysis, render_test_design


class PromptTest(unittest.TestCase):
    def test_test_analysis_prompt(self) -> None:
        text = render_test_analysis("Проверить публикацию")
        self.assertIn("Проверить публикацию", text)
        self.assertNotIn("{{TASK}}", text)
        self.assertNotIn("{{DATA_DIR}}", text)

    def test_test_design_prompt(self) -> None:
        text = render_test_design("только active")
        self.assertIn("только active", text)
        self.assertNotIn("{{RULES}}", text)
        self.assertNotIn("{{DATA_DIR}}", text)

    def test_cli_prompt(self) -> None:
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = main(["prompt", "gen-check-list", "--rules", "r"])
        self.assertEqual(code, 0)
        self.assertIn("Правила совместимости", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()
