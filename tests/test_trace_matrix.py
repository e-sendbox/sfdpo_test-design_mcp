from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sfdpo_test_design_mcp.trace_matrix import check_trace_matrix


class CoverRepoTest(unittest.TestCase):
    def make_data(self, root: Path) -> None:
        (root / "actions.csv").write_text(
            "id,title,mс\nA-01,First,0\nA-02,Second,0\n",
            encoding="utf-8",
        )
        (root / "states.csv").write_text(
            "id,title,mс\nS-01,Ready,0\nS-02,Idle,0\n",
            encoding="utf-8",
        )
        (root / "datasets.csv").write_text(
            "id,title,mс\nD-01,Data,0\n",
            encoding="utf-8",
        )
        (root / "goals.csv").write_text(
            "id,title,mс\nG-01,First goal,0\nG-02,Second goal,0\n",
            encoding="utf-8",
        )
        (root / "tests.csv").write_text(
            "id,kind,actions,state,datasets,goals,covers,priority,rationale,status\n"
            'T-001,functional,A-01,S-01,D-01,"G-01,G-02",'
            '"A-01,S-01,D-01,G-01,G-02",P0,Basic,planned\n'
            'T-002,functional,A-02,S-01,D-01,G-01,'
            '"A-02,S-01,D-01,G-01",P1,Basic,planned\n',
            encoding="utf-8",
        )

    def test_counts_and_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_data(root)
            report = check_trace_matrix(root)
            self.assertTrue(report["ok"])
            self.assertEqual(
                report["rows"],
                [
                    {"type": "actions", "molecules": 2, "p35_per_test": 1.0, "without_tests": 0},
                    {"type": "states", "molecules": 2, "p35_per_test": 1.0, "without_tests": 1},
                    {"type": "datasets", "molecules": 1, "p35_per_test": 1.0, "without_tests": 0},
                    {"type": "goals", "molecules": 2, "p35_per_test": 1.35, "without_tests": 0},
                ],
            )
            actions = (root / "actions.csv").read_text(encoding="utf-8")
            self.assertIn("A-01,First,1", actions)
            self.assertIn("A-02,Second,1", actions)
            report_csv = (root / "checks" / "cover_repo.csv").read_text(encoding="utf-8")
            self.assertIn("type,molecules,p35_per_test,without_tests", report_csv)

    def test_missing_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            report = check_trace_matrix(Path(tmp))
            self.assertFalse(report["ok"])
            self.assertTrue(any("missing file" in error for error in report["errors"]))


if __name__ == "__main__":
    unittest.main()
