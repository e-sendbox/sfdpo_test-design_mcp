from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from .lean4 import check_lean4 as run_lean4
from .prompts import render_test_analysis, render_test_design
from .reset import reset as run_reset
from .test_cases import generate_test_cases as run_gen_test_cases
from .trace_matrix import check_trace_matrix as run_trace_matrix


def print_json(value: Any) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2))


def command_prompt_gen_molecule(args: argparse.Namespace) -> int:
    print(render_test_analysis(args.task))
    return 0


def command_prompt_gen_check_list(args: argparse.Namespace) -> int:
    print(render_test_design(args.rules))
    return 0


def command_gen_test_cases(args: argparse.Namespace) -> int:
    report = run_gen_test_cases()
    print_json(report)
    return 0 if report.get("ok") else 1


def command_check_trace_matrix(args: argparse.Namespace) -> int:
    report = run_trace_matrix()
    print_json(report)
    return 0 if report.get("ok") else 1


def command_check_lean4(args: argparse.Namespace) -> int:
    report = run_lean4(args.file)
    print_json(report)
    return 0 if report.get("ok") else 1


def command_reset(args: argparse.Namespace) -> int:
    report = run_reset(args.confirm)
    print_json(report)
    if not args.confirm:
        return 0
    return 0 if report.get("ok") else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sfdpo-test-design",
        description="Manual commands for sfdpo_test-design_mcp",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    prompt = subparsers.add_parser("prompt", help="render a prompt")
    prompt_sub = prompt.add_subparsers(dest="prompt_name", required=True)

    molecule = prompt_sub.add_parser("gen-molecule", help="render gen_molecule prompt")
    molecule.add_argument("--task", required=True)
    molecule.set_defaults(handler=command_prompt_gen_molecule)

    check_list = prompt_sub.add_parser("gen-check-list", help="render gen_check_list prompt")
    check_list.add_argument("--rules", default="")
    check_list.set_defaults(handler=command_prompt_gen_check_list)

    test_cases = subparsers.add_parser(
        "gen-test-cases",
        help="generate Qase-compatible test cases CSV",
    )
    test_cases.set_defaults(handler=command_gen_test_cases)

    trace = subparsers.add_parser(
        "check-trace-matrix",
        help="count molecule usage and build cover_repo.csv",
    )
    trace.set_defaults(handler=command_check_trace_matrix)

    lean = subparsers.add_parser("check-lean4", help="compile Lean hypotheses")
    lean.add_argument("--file", default="Hypotheses.lean")
    lean.set_defaults(handler=command_check_lean4)

    reset = subparsers.add_parser("reset", help="reset artifacts to templates")
    reset.add_argument("--confirm", action="store_true")
    reset.set_defaults(handler=command_reset)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.handler(args))
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
