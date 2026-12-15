from __future__ import annotations

import csv
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sfdpo_test_design_mcp import cli
from sfdpo_test_design_mcp.test_cases import QASE_COLUMNS, generate_test_cases


class TestCasesTest(unittest.TestCase):
    def make_data(self, root: Path) -> None:
        (root / "actions.csv").write_text(
            "id,title,mс\n"
            "A-01,Опубликовать событие,0\n"
            "A-02,Прочитать событие,0\n",
            encoding="utf-8",
        )
        (root / "states.csv").write_text(
            "id,title,mс\n"
            "S-01,Брокер доступен; топик пуст,0\n",
            encoding="utf-8",
        )
        (root / "datasets.csv").write_text(
            "id,title,mс\n"
            "D-01,Минимальный конверт,0\n",
            encoding="utf-8",
        )
        (root / "goals.csv").write_text(
            "id,title,mс\n"
            "G-01,Публикация подтверждена,0\n"
            "G-02,Конверт не искажён,0\n",
            encoding="utf-8",
        )
        (root / "tests.csv").write_text(
            "id,kind,actions,state,datasets,goals,covers,priority,rationale,status\n"
            'T-001,functional,A-01,S-01,D-01,"G-01,G-02",'
            '"A-01;S-01;D-01;G-01,G-02",P0,Минимальный конверт ок,planned\n'
            'T-002,functional,A-02,S-01,D-01,G-01,'
            '"A-02;S-01;D-01;G-01",P1,Чтение ок,planned\n',
            encoding="utf-8",
        )

    def read_output(self, path: Path) -> tuple[list[str], list[dict[str, str]]]:
        with path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            return list(reader.fieldnames or []), list(reader)

    def decode_step(self, value: str) -> str:
        self.assertTrue(value.startswith("1. "), value)
        return json.loads(value[len("1. ") :])

    def test_generates_qase_csv(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_data(root)
            now = datetime(2026, 12, 15, 11, 33, 5)
            report = generate_test_cases(root, now=now)
            self.assertTrue(report["ok"], report)
            self.assertEqual(report["cases"], 2)
            self.assertEqual(report["suites"], 2)
            self.assertEqual(Path(report["path"]).name, "test_cases_2026-12-15_113305.csv")
            self.assertRegex(Path(report["path"]).name, r"^test_cases_\d{4}-\d{2}-\d{2}_\d{6}\.csv$")

            fieldnames, rows = self.read_output(Path(report["path"]))
            self.assertEqual(fieldnames, QASE_COLUMNS)
            self.assertEqual(len(rows), 4)

            suite_rows = rows[:2]
            self.assertEqual(suite_rows[0]["suite_id"], "1")
            self.assertEqual(suite_rows[0]["suite"], "A-01. Опубликовать событие")
            self.assertEqual(suite_rows[0]["suite_without_cases"], "1")
            self.assertEqual(suite_rows[1]["suite_id"], "2")
            self.assertEqual(suite_rows[1]["suite"], "A-02. Прочитать событие")
            self.assertEqual(suite_rows[1]["suite_without_cases"], "1")

            first = rows[2]
            self.assertEqual(first["v2.id"], "")
            self.assertEqual(first["title"], "T-001. Минимальный конверт ок")
            self.assertIn("A-01", first["description"])
            self.assertIn("G-02", first["description"])
            self.assertEqual(
                first["preconditions"], "Брокер доступен; топик пуст"
            )
            self.assertEqual(first["priority"], "high")
            self.assertEqual(first["type"], "functional")
            self.assertEqual(first["automation"], "to-be-automated")
            self.assertEqual(first["status"], "draft")
            self.assertEqual(first["steps_type"], "classic")
            self.assertEqual(
                self.decode_step(first["steps_actions"]), "Опубликовать событие"
            )
            self.assertEqual(
                self.decode_step(first["steps_result"]),
                "Публикация подтверждена\nКонверт не искажён",
            )
            self.assertEqual(self.decode_step(first["steps_data"]), "Минимальный конверт")
            self.assertEqual(first["suite_id"], "1")
            self.assertEqual(first["suite"], "A-01. Опубликовать событие")
            self.assertEqual(first["suite_without_cases"], "")

            second = rows[3]
            self.assertEqual(second["title"], "T-002. Чтение ок")
            self.assertEqual(second["priority"], "medium")
            self.assertEqual(second["suite_id"], "2")

    def test_each_run_creates_timestamped_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_data(root)
            first = generate_test_cases(root, now=datetime(2026, 12, 15, 11, 33, 5))
            second = generate_test_cases(root, now=datetime(2026, 12, 15, 11, 33, 6))
            self.assertTrue(first["ok"], first)
            self.assertTrue(second["ok"], second)
            self.assertEqual(Path(first["path"]).name, "test_cases_2026-12-15_113305.csv")
            self.assertEqual(Path(second["path"]).name, "test_cases_2026-12-15_113306.csv")
            self.assertTrue(Path(first["path"]).is_file())
            self.assertTrue(Path(second["path"]).is_file())

    def test_errors_do_not_overwrite_existing_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_data(root)
            report = generate_test_cases(root, now=datetime(2026, 12, 15, 11, 33, 5))
            self.assertTrue(report["ok"], report)
            output = Path(report["path"])
            original = output.read_text(encoding="utf-8")

            tests = root / "tests.csv"
            tests.write_text(
                tests.read_text(encoding="utf-8").replace(
                    "A-01,S-01,D-01", "A-99,S-01,D-01"
                ),
                encoding="utf-8",
            )
            failed = generate_test_cases(root, now=datetime(2026, 12, 15, 11, 33, 6))
            self.assertFalse(failed["ok"])
            self.assertTrue(
                any("unknown actions id A-99" in error for error in failed["errors"])
            )
            self.assertEqual(output.read_text(encoding="utf-8"), original)
            self.assertFalse(Path(failed["path"]).exists())

            self.make_data(root)
            tests.write_text(
                tests.read_text(encoding="utf-8").replace(",P0,", ",P9,"),
                encoding="utf-8",
            )
            failed = generate_test_cases(root, now=datetime(2026, 12, 15, 11, 33, 7))
            self.assertFalse(failed["ok"])
            self.assertTrue(
                any("unsupported priority" in error for error in failed["errors"])
            )

    def test_missing_tests_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_data(root)
            (root / "tests.csv").unlink()
            report = generate_test_cases(root, now=datetime(2026, 12, 15, 11, 33, 5))
            self.assertFalse(report["ok"])
            self.assertTrue(any("missing file" in error for error in report["errors"]))
            self.assertFalse(Path(report["path"]).exists())

    def test_template_header_matches_generated_columns(self) -> None:
        template = (
            Path(__file__).resolve().parents[1]
            / "data"
            / "test_cases.csv.template"
        )
        with template.open("r", encoding="utf-8", newline="") as handle:
            header = next(csv.reader(handle))
        self.assertEqual(header, QASE_COLUMNS)

    def test_cli_command(self) -> None:
        buffer = io.StringIO()
        result = {
            "ok": True,
            "errors": [],
            "path": "/tmp/test_cases.csv",
            "cases": 1,
            "suites": 1,
        }
        with patch.object(cli, "run_gen_test_cases", return_value=result):
            with redirect_stdout(buffer):
                code = cli.main(["gen-test-cases"])
        self.assertEqual(code, 0)
        self.assertIn("test_cases.csv", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()
