from __future__ import annotations

from typing import Any

try:
    from mcp.server.mcpserver import MCPServer
except ImportError:
    try:
        from mcp.server import MCPServer
    except ImportError:
        from mcp.server.fastmcp import FastMCP as MCPServer

from .lean4 import check_lean4 as run_lean4
from .prompts import render_test_analysis, render_test_design
from .reset import reset as run_reset
from .test_cases import generate_test_cases as run_gen_test_cases
from .trace_matrix import check_trace_matrix as run_trace_matrix

INSTRUCTIONS = """\
Workflow:
1. For test analysis call prepare_test_analysis and follow the returned instructions.
2. For test design call prepare_test_design and follow the returned instructions.
3. After tests.csv is ready call check_trace_matrix to fill mс and build cover_repo.csv.
4. Call gen_test_cases to export tests.csv and A/S/D/G as a Qase-compatible CSV.
5. A human writes Lean hypotheses; call check_lean4 to compile them.
6. Call reset only after an explicit human request.
"""

mcp = MCPServer("sfdpo_test-design_mcp", instructions=INSTRUCTIONS)


@mcp.prompt()
def gen_molecule(task: str) -> str:
    """Заполнить четыре CSV-списка A/S/D/G по тексту задачи."""
    return render_test_analysis(task)


@mcp.prompt()
def gen_check_list(rules: str = "") -> str:
    """Собрать tests.csv из A/S/D/G по алгоритму совместимых троек."""
    return render_test_design(rules)


@mcp.tool()
def prepare_test_analysis(task: str) -> str:
    """Вернуть инструкцию тест-анализа; агент выполняет её и заполняет A/S/D/G."""
    return render_test_analysis(task)


@mcp.tool()
def prepare_test_design(rules: str = "") -> str:
    """Вернуть инструкцию тест-дизайна; агент выполняет её и собирает tests.csv."""
    return render_test_design(rules)


@mcp.tool()
def check_trace_matrix() -> dict[str, Any]:
    """Посчитать вхождения A/S/D/G в tests.csv и собрать cover_repo.csv."""
    return run_trace_matrix()


@mcp.tool()
def gen_test_cases() -> dict[str, Any]:
    """Сгенерировать CSV тест-кейсов в формате Qase из tests.csv и A/S/D/G."""
    return run_gen_test_cases()


@mcp.tool()
def check_lean4(file: str = "Hypotheses.lean") -> dict[str, Any]:
    """Скомпилировать человеческие Lean 4 гипотезы через lake env lean."""
    return run_lean4(file)


@mcp.tool()
def reset(confirm: bool = False) -> dict[str, Any]:
    """Сбросить все заполненные артефакты и восстановить пустые шаблоны."""
    return run_reset(confirm)


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
