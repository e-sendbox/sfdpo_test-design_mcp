from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Any

from .paths import data_dir

COUNT_COLUMN = "mс"

RAW_FILES = {
    "actions": "actions.csv",
    "states": "states.csv",
    "datasets": "datasets.csv",
    "goals": "goals.csv",
}

TEST_COLUMNS = {
    "actions": "actions",
    "states": "state",
    "datasets": "datasets",
    "goals": "goals",
}

REPORT_COLUMNS = ["type", "molecules", "p35_per_test", "without_tests"]


def split_ids(value: str | None) -> list[str]:
    if not value:
        return []
    result: list[str] = []
    for part in value.replace(";", ",").replace("\n", ",").split(","):
        item = part.strip()
        if item and item not in result:
            result.append(item)
    return result


def read_csv(path: Path) -> tuple[list[dict[str, str]], list[str], list[str]]:
    if not path.is_file():
        return [], [], [f"missing file: {path}"]
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            return [], [], [f"missing header: {path}"]
        fieldnames = [name.strip() for name in reader.fieldnames]
        rows: list[dict[str, str]] = []
        for row in reader:
            clean = {
                str(key).strip(): (value or "").strip()
                for key, value in row.items()
                if key is not None
            }
            if any(clean.values()):
                rows.append(clean)
    return rows, fieldnames, []


def percentile(values: list[int], percent: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return float(ordered[0])
    rank = (len(ordered) - 1) * percent / 100
    lower = math.floor(rank)
    upper = math.ceil(rank)
    if lower == upper:
        return float(ordered[lower])
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (rank - lower)


def write_raw(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    columns = [name for name in fieldnames if name != COUNT_COLUMN] + [COUNT_COLUMN]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({name: row.get(name, "") for name in columns})


def check_trace_matrix(data_root: Path | None = None) -> dict[str, Any]:
    root = data_root or data_dir()
    raw: dict[str, dict[str, Any]] = {}
    errors: list[str] = []

    for item_type, filename in RAW_FILES.items():
        rows, fieldnames, file_errors = read_csv(root / filename)
        errors.extend(file_errors)
        ids: list[str] = []
        seen: set[str] = set()
        for line, row in enumerate(rows, start=2):
            item_id = row.get("id", "")
            if not item_id:
                errors.append(f"{filename}:{line}: empty id")
                continue
            if item_id in seen:
                errors.append(f"{filename}:{line}: duplicate id {item_id}")
                continue
            seen.add(item_id)
            ids.append(item_id)
        raw[item_type] = {
            "path": root / filename,
            "rows": rows,
            "fieldnames": fieldnames,
            "ids": ids,
        }

    test_rows, test_fieldnames, test_errors = read_csv(root / "tests.csv")
    errors.extend(test_errors)
    missing_test_columns = [
        name for name in TEST_COLUMNS.values() if name not in test_fieldnames
    ]
    for name in missing_test_columns:
        errors.append(f"tests.csv: missing column {name}")

    test_refs: dict[str, list[set[str]]] = {name: [] for name in RAW_FILES}
    for row in test_rows:
        for item_type, column in TEST_COLUMNS.items():
            test_refs[item_type].append(set(split_ids(row.get(column))))

    report_rows: list[dict[str, Any]] = []
    for item_type, data in raw.items():
        ids = data["ids"]
        id_set = set(ids)
        counts = {item_id: 0 for item_id in ids}
        per_test: list[int] = []
        for refs in test_refs[item_type]:
            known = refs & id_set
            per_test.append(len(known))
            for item_id in known:
                counts[item_id] += 1

        for row in data["rows"]:
            item_id = row.get("id", "")
            row[COUNT_COLUMN] = str(counts.get(item_id, 0))

        if data["fieldnames"]:
            write_raw(data["path"], data["rows"], data["fieldnames"])

        report_rows.append(
            {
                "type": item_type,
                "molecules": len(ids),
                "p35_per_test": round(percentile(per_test, 35), 2),
                "without_tests": sum(1 for value in counts.values() if value == 0),
            }
        )

    checks = root / "checks"
    checks.mkdir(parents=True, exist_ok=True)
    report_path = checks / "cover_repo.csv"
    with report_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=REPORT_COLUMNS)
        writer.writeheader()
        writer.writerows(report_rows)

    return {
        "ok": not errors,
        "errors": errors,
        "rows": report_rows,
        "report_path": str(report_path),
    }
