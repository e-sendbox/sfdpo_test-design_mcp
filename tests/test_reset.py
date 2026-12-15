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

    def test_reset_restores_tests_and_test_cases(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_root(root)

            preview = reset(confirm=False, data_root=root)
            self.assertFalse(preview["ok"])
            self.assertTrue(
                any(path.endswith("test_cases.csv") for path in preview["would_remove"])
            )

            report = reset(confirm=True, data_root=root)
            self.assertTrue(report["ok"], report)
            self.assertEqual(
                (root / "test_cases.csv").read_text(encoding="utf-8"),
                "template test_cases.csv\n",
            )
            self.assertEqual(
                (root / "tests.csv").read_text(encoding="utf-8"),
                "template tests.csv\n",
            )


if __name__ == "__main__":
    unittest.main()
