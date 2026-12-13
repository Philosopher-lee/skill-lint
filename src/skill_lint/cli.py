from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from . import __version__
from .linter import lint_directory, lint_file
from .models import LintReport


def _print_report(report: LintReport) -> None:
    status = "OK" if report.ok else "FAIL"
    print(
        f"[{status}] {report.path} (~{report.estimated_tokens} tokens, "
        f"errors={report.error_count}, warnings={report.warning_count})"
    )
    for f in report.findings:
        loc = f" (line {f.line})" if f.line else ""
        print(f"  [{f.severity.value.upper()}] {f.code}{loc}: {f.message}")
        if f.hint:
            print(f"    hint: {f.hint}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="skill-lint",
        description="Validate, lint, and audit AI agent skills (SKILL.md, AGENTS.md, CLAUDE.md).",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "targets",
        nargs="*",
        default=["."],
        help="Files or directories to scan (default: current directory).",
    )
    parser.add_argument("--max-tokens", type=int, default=4000, help="Warn if file exceeds token budget.")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as non-zero exit status.")
    parser.add_argument("--json", action="store_true", help="Output JSON report.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    reports: list[LintReport] = []

    for raw in args.targets:
        target = Path(raw).expanduser()
        if target.is_dir():
            reports.extend(lint_directory(target, max_tokens=args.max_tokens))
        else:
            reports.append(lint_file(target, max_tokens=args.max_tokens))

    has_errors = any(not r.ok for r in reports)
    has_warnings = any(r.warning_count > 0 for r in reports)
    overall_ok = not has_errors and (not args.strict or not has_warnings)

    if args.json:
        print(json.dumps({"ok": overall_ok, "reports": [r.to_dict() for r in reports]}, indent=2))
    else:
        if not reports:
            print("No SKILL.md, AGENTS.md, CLAUDE.md, or .cursorrules files found.")
        for report in reports:
            _print_report(report)

    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
