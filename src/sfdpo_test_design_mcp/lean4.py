from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from .paths import data_dir, safe_path


def check_lean4(file_name: str = "Hypotheses.lean", timeout: int = 300) -> dict[str, Any]:
    root = data_dir()
    lean_root = safe_path(root, "lean")
    try:
        path = safe_path(lean_root, file_name)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not path.is_file():
        return {
            "ok": False,
            "error": f"missing Lean file: {path}",
            "hint": "copy data/lean/Hypotheses.lean.template to data/lean/Hypotheses.lean",
        }
    if shutil.which("lake") is None:
        return {
            "ok": False,
            "error": "lake is not installed or not in PATH",
            "hint": "install Lean 4 via elan and source $HOME/.elan/env",
        }

    relative = path.relative_to(lean_root)
    command = ["lake", "env", "lean", str(relative)]
    try:
        completed = subprocess.run(
            command,
            cwd=lean_root,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        result = {
            "ok": completed.returncode == 0,
            "command": command,
            "cwd": str(lean_root),
            "returncode": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
        }
    except subprocess.TimeoutExpired as exc:
        result = {
            "ok": False,
            "command": command,
            "cwd": str(lean_root),
            "error": f"Lean timed out after {timeout} seconds",
            "stdout": (exc.stdout or "") if isinstance(exc.stdout, str) else "",
            "stderr": (exc.stderr or "") if isinstance(exc.stderr, str) else "",
        }

    checks = safe_path(root, "checks")
    checks.mkdir(parents=True, exist_ok=True)
    (checks / "lean4.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    lines = [
        "# Lean 4 check",
        "",
        f"Result: {'PASS' if result['ok'] else 'FAIL'}",
        f"Command: `{' '.join(command)}`",
        "",
    ]
    for key in ("error", "stdout", "stderr"):
        value = result.get(key)
        if value:
            lines.extend([f"## {key}", "", "```text", str(value).rstrip(), "```", ""])
    (checks / "lean4.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    result["report_path"] = str(checks / "lean4.md")
    return result
