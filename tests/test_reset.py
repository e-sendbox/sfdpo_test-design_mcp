from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sfdpo_test_design_mcp.reset import ARTIFACT_TEMPLATES, reset


class ResetTest(unittest.TestCase):
    def make_root(self, root: Path) -> None:
        for target, template in ARTIFACT_TEMPLATES.items():
            template_path = root / template
            template_path.parent.mkdir(parents=True, exist_ok=True)
            template_path.write_text(f"template {target}\n", encoding="utf-8")
            target_path = root / target
            target_path.parent.mkdir(parents=True, exist_ok=True)
            target_path.write_text(f"artifact {target}\n", encoding="utf-8")
        template_path = root / "test_cases.csv.template"
        template_path.write_text("template test_cases\n", encoding="utf-8")
        (root / "test_cases.csv").write_text("legacy\n", encoding="utf-8")
        (root / "test_cases_2026-12-15_113305.csv").write_text(
            "generated one\n", encoding="utf-8"
        )
        (root / "test_cases_2026-12-15_113306.csv").write_text(
            "generated two\n", encoding="utf-8"
        )

    def test_reset_restores_tests_and_removes_generated_test_cases(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_root(root)

            preview = reset(confirm=False, data_root=root)
            self.assertFalse(preview["ok"])
            self.assertTrue(
                any(path.endswith("test_cases.csv") for path in preview["would_remove"])
            )
            self.assertTrue(
                any(
                    path.endswith("test_cases_2026-12-15_113305.csv")
                    for path in preview["would_remove"]
                )
            )

            report = reset(confirm=True, data_root=root)
            self.assertTrue(report["ok"], report)
            self.assertEqual(
                (root / "tests.csv").read_text(encoding="utf-8"),
                "template tests.csv\n",
            )
            self.assertFalse((root / "test_cases.csv").exists())
            self.assertFalse((root / "test_cases_2026-12-15_113305.csv").exists())
            self.assertFalse((root / "test_cases_2026-12-15_113306.csv").exists())
            self.assertEqual(
                (root / "test_cases.csv.template").read_text(encoding="utf-8"),
                "template test_cases\n",
            )


if __name__ == "__main__":
    unittest.main()
