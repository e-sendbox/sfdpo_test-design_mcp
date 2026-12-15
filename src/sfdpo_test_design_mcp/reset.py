from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from .paths import data_dir, safe_path

ARTIFACT_TEMPLATES = {
    "actions.csv": "actions.csv.template",
    "states.csv": "states.csv.template",
    "datasets.csv": "datasets.csv.template",
    "goals.csv": "goals.csv.template",
    "tests.csv": "tests.csv.template",
    "lean/Hypotheses.lean": "lean/Hypotheses.lean.template",
}


def reset(
    confirm: bool = False, data_root: Path | None = None
) -> dict[str, Any]:
    root = data_root or data_dir()
    checks = safe_path(root, "checks")
    lean = safe_path(root, "lean")
    build = safe_path(root, "build")

    generated_test_cases: list[Path] = []
    legacy_test_cases = safe_path(root, "test_cases.csv")
    if legacy_test_cases.exists():
        generated_test_cases.append(legacy_test_cases)
    for path in sorted(root.glob("test_cases_*.csv")):
        if path.is_file():
            generated_test_cases.append(safe_path(root, path.name))

    would_remove = [
        str(safe_path(root, name))
        for name in ARTIFACT_TEMPLATES
        if safe_path(root, name).exists()
    ]
    would_remove.extend(str(path) for path in generated_test_cases)
    would_remove.extend(
        str(path)
        for path in (checks, lean / ".lake", build)
        if path.exists()
    )

    if not confirm:
        return {
            "ok": False,
            "message": "reset requires confirm=true",
            "would_remove": would_remove,
        }

    for name in ARTIFACT_TEMPLATES:
        target = safe_path(root, name)
        if target.exists():
            target.unlink()

    for path in generated_test_cases:
        if path.exists():
            path.unlink()

    if checks.exists():
        for child in checks.iterdir():
            if child.name == ".gitkeep":
                continue
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()

    for path in (lean / ".lake", build):
        if path.exists():
            shutil.rmtree(path)

    missing_templates: list[str] = []
    for target_name, template_name in ARTIFACT_TEMPLATES.items():
        template = safe_path(root, template_name)
        target = safe_path(root, target_name)
        if not template.is_file():
            missing_templates.append(str(template))
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(template, target)

    return {
        "ok": not missing_templates,
        "removed": would_remove,
        "missing_templates": missing_templates,
        "restored": [
            str(safe_path(root, name))
            for name in ARTIFACT_TEMPLATES
            if safe_path(root, name).exists()
        ],
    }
