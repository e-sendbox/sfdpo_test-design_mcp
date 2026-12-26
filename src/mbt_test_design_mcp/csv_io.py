from __future__ import annotations

import csv
from pathlib import Path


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
