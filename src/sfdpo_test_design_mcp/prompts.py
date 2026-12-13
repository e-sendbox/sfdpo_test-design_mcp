from __future__ import annotations

from pathlib import Path

from .paths import data_dir

PROMPT_DIR = Path(__file__).resolve().parents[2] / "prompts"


def render_prompt(name: str, values: dict[str, str]) -> str:
    text = (PROMPT_DIR / name).read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def render_test_analysis(task: str) -> str:
    return render_prompt(
        "gen_molecule.md",
        {
            "TASK": task,
            "DATA_DIR": str(data_dir()),
        },
    )


def render_test_design(rules: str = "") -> str:
    return render_prompt(
        "gen_check_list.md",
        {
            "RULES": rules,
            "DATA_DIR": str(data_dir()),
        },
    )
