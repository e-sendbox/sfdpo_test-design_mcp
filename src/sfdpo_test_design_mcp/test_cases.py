from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from .csv_io import read_csv, split_ids
from .paths import data_dir, safe_path

OUTPUT_PREFIX = "test_cases"
OUTPUT_SUFFIX = ".csv"
TIMESTAMP_FORMAT = "%Y-%m-%d_%H%M%S"

QASE_COLUMNS = [
    "v2.id",
    "title",
    "description",
    "preconditions",
    "postconditions",
    "tags",
    "priority",
    "severity",
    "type",
    "behavior",
    "automation",
    "status",
    "is_flaky",
    "layer",
    "steps_type",
    "steps_actions",
    "steps_result",
    "steps_data",
    "milestone_id",
    "milestone",
    "suite_id",
    "suite_parent_id",
    "suite",
    "suite_without_cases",
    "parameters",
    "is_muted",
]

PRIORITY_SLUGS = {"P0": "high", "P1": "medium", "P2": "low"}

QASE_TYPES = {
    "other",
    "functional",
    "smoke",
    "regression",
    "security",
    "usability",
    "performance",
    "acceptance",
    "compatibility",
    "integration",
    "exploratory",
}

STATUS_SLUGS = {
    "planned": ("to-be-automated", "draft"),
    "automated": ("automated", "actual"),
    "deprecated": ("", "deprecated"),
}

REQUIRED_TEST_COLUMNS = [
    "id",
    "kind",
    "actions",
    "state",
    "datasets",
    "goals",
    "priority",
    "rationale",
    "status",
]

RAW_FILES = {
    "actions": "actions.csv",
    "states": "states.csv",
    "datasets": "datasets.csv",
    "goals": "goals.csv",
}


def output_filename(now: datetime | None = None) -> str:
    timestamp = (now or datetime.now()).strftime(TIMESTAMP_FORMAT)
    return f"{OUTPUT_PREFIX}_{timestamp}{OUTPUT_SUFFIX}"


def qase_steps(steps: list[str]) -> str:
    lines = [
        f"{number}. {json.dumps(content, ensure_ascii=False)}"
        for number, content in enumerate(steps, start=1)
    ]
    return "\n".join(lines)


def load_titles(root: Path, filename: str, errors: list[str]) -> dict[str, str]:
    rows, _, file_errors = read_csv(root / filename)
    errors.extend(file_errors)
    titles: dict[str, str] = {}
    for line, row in enumerate(rows, start=2):
        item_id = row.get("id", "")
        if not item_id:
            errors.append(f"{filename}:{line}: empty id")
            continue
        if item_id in titles:
            errors.append(f"{filename}:{line}: duplicate id {item_id}")
            continue
        title = row.get("title", "")
        if not title:
            errors.append(f"{filename}:{line}: empty title for {item_id}")
            continue
        titles[item_id] = title
    return titles


def build_cases(
    root: Path, errors: list[str]
) -> tuple[dict[str, str], list[dict[str, str]]]:
    titles = {
        item_type: load_titles(root, filename, errors)
        for item_type, filename in RAW_FILES.items()
    }

    test_rows, test_fieldnames, test_errors = read_csv(root / "tests.csv")
    if test_errors:
        errors.extend(test_errors)
        return titles["actions"], []

    missing_columns = [
        name for name in REQUIRED_TEST_COLUMNS if name not in test_fieldnames
    ]
    if missing_columns:
        errors.append(f"tests.csv: missing columns: {', '.join(missing_columns)}")
        return titles["actions"], []

    if not test_rows:
        errors.append("tests.csv: no test cases")
        return titles["actions"], []

    cases: list[dict[str, str]] = []
    seen: set[str] = set()

    for line, row in enumerate(test_rows, start=2):
        row_errors: list[str] = []
        test_id = row.get("id", "")
        if not test_id:
            row_errors.append(f"tests.csv:{line}: empty id")
        elif test_id in seen:
            row_errors.append(f"tests.csv:{line}: duplicate id {test_id}")
        else:
            seen.add(test_id)

        rationale = row.get("rationale", "")
        if not rationale:
            row_errors.append(f"tests.csv:{line}: empty rationale")

        action_ids = split_ids(row.get("actions"))
        state_ids = split_ids(row.get("state"))
        dataset_ids = split_ids(row.get("datasets"))
        goal_ids = split_ids(row.get("goals"))

        if len(action_ids) != 1:
            row_errors.append(f"tests.csv:{line}: expected one action id")
        if len(state_ids) != 1:
            row_errors.append(f"tests.csv:{line}: expected one state id")
        if len(dataset_ids) != 1:
            row_errors.append(f"tests.csv:{line}: expected one dataset id")
        if not goal_ids:
            row_errors.append(f"tests.csv:{line}: expected at least one goal id")

        for item_type, ids in (
            ("actions", action_ids),
            ("states", state_ids),
            ("datasets", dataset_ids),
            ("goals", goal_ids),
        ):
            for item_id in ids:
                if item_id not in titles[item_type]:
                    row_errors.append(
                        f"tests.csv:{line}: unknown {item_type} id {item_id}"
                    )

        priority = row.get("priority", "").upper()
        if priority not in PRIORITY_SLUGS:
            row_errors.append(
                f"tests.csv:{line}: unsupported priority {row.get('priority', '')!r}"
            )

        kind = row.get("kind", "").lower()
        if kind not in QASE_TYPES:
            row_errors.append(f"tests.csv:{line}: unsupported kind {row.get('kind', '')!r}")

        status = row.get("status", "").lower()
        if status not in STATUS_SLUGS:
            row_errors.append(f"tests.csv:{line}: unsupported status {row.get('status', '')!r}")

        if row_errors:
            errors.extend(row_errors)
            continue

        action_id = action_ids[0]
        state_id = state_ids[0]
        dataset_id = dataset_ids[0]
        automation, status_slug = STATUS_SLUGS[status]

        cases.append(
            {
                "id": test_id,
                "action_id": action_id,
                "title": f"{test_id}. {rationale}",
                "description": (
                    f"Трассировка: {action_id}, {state_id}, {dataset_id}, "
                    + ", ".join(goal_ids)
                ),
                "preconditions": titles["states"][state_id],
                "priority": PRIORITY_SLUGS[priority],
                "type": kind,
                "automation": automation,
                "status": status_slug,
                "steps_actions": qase_steps([titles["actions"][action_id]]),
                "steps_result": qase_steps(
                    ["\n".join(titles["goals"][goal_id] for goal_id in goal_ids)]
                ),
                "steps_data": qase_steps([titles["datasets"][dataset_id]]),
            }
        )

    return titles["actions"], cases


def blank_row() -> dict[str, str]:
    return {column: "" for column in QASE_COLUMNS}


def build_rows(root: Path, errors: list[str]) -> tuple[list[dict[str, str]], int]:
    action_titles, cases = build_cases(root, errors)
    if errors:
        return [], 0

    suite_rows: list[dict[str, str]] = []
    suites: dict[str, tuple[str, str]] = {}
    used_actions = {case["action_id"] for case in cases}

    for action_id, action_title in action_titles.items():
        if action_id not in used_actions:
            continue
        suite_id = str(len(suite_rows) + 1)
        suite_name = f"{action_id}. {action_title}"
        suites[action_id] = (suite_id, suite_name)
        row = blank_row()
        row["suite_id"] = suite_id
        row["suite"] = suite_name
        row["suite_without_cases"] = "1"
        suite_rows.append(row)

    case_rows: list[dict[str, str]] = []
    for case in cases:
        suite_id, suite_name = suites[case["action_id"]]
        row = blank_row()
        row["title"] = case["title"]
        row["description"] = case["description"]
        row["preconditions"] = case["preconditions"]
        row["priority"] = case["priority"]
        row["type"] = case["type"]
        row["automation"] = case["automation"]
        row["status"] = case["status"]
        row["steps_type"] = "classic"
        row["steps_actions"] = case["steps_actions"]
        row["steps_result"] = case["steps_result"]
        row["steps_data"] = case["steps_data"]
        row["suite_id"] = suite_id
        row["suite"] = suite_name
        case_rows.append(row)

    return suite_rows + case_rows, len(case_rows)


def generate_test_cases(
    data_root: Path | None = None, now: datetime | None = None
) -> dict[str, Any]:
    root = data_root or data_dir()
    errors: list[str] = []
    rows, cases_count = build_rows(root, errors)
    output_path = safe_path(root, output_filename(now))

    if errors:
        return {
            "ok": False,
            "errors": errors,
            "path": str(output_path),
            "cases": 0,
            "suites": 0,
        }

    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=QASE_COLUMNS, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)

    return {
        "ok": True,
        "errors": [],
        "path": str(output_path),
        "cases": cases_count,
        "suites": len(rows) - cases_count,
    }
