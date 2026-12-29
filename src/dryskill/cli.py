"""The dryskill command line interface.

Exit codes:
    0   no findings at or above the failure level
    1   at least one finding at or above the failure level (default: high)
    2   usage error (missing paths, unresolvable skills)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .engine import DiscoveryError, analyze_file, discover_skill_files
from .model import SEVERITY_ORDER, Severity
from .report import Painter, render_markdown, render_summary, render_terminal

from typing import Optional

__version__ = "1.0.0"

_LEVELS = ["critical", "high", "medium", "low", "info", "none"]


def _level_from_label(label: str) -> Optional[Severity]:
    if label == "none":
        return None
    return next(s for s in SEVERITY_ORDER if s.label == label)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dryskill",
        description=(
            "Dry-run AI agent skills: see every command your agent would be told to "
            "run, with risks flagged, before you install the skill."
        ),
    )
    parser.add_argument(
        "paths",
        nargs="+",
        metavar="PATH",
        help="a SKILL.md file, a skill directory, or a directory of skills",
    )
    parser.add_argument(
        "--format",
        choices=["terminal", "markdown", "json"],
        default="terminal",
        help="output format (default: terminal)",
    )
    parser.add_argument(
        "--fail-level",
        choices=_LEVELS,
        default="high",
        help="exit 1 when findings reach this severity (default: high; 'none' never fails)",
    )
    parser.add_argument("--no-color", action="store_true", help="disable ANSI colors")
    parser.add_argument("--version", action="version", version=f"dryskill {__version__}")
    return parser


def _collect(paths: list[str]) -> list[Path]:
    files: list[Path] = []
    problems: list[str] = []
    for raw in paths:
        p = Path(raw).expanduser()
        try:
            files.extend(discover_skill_files(p))
        except DiscoveryError as exc:
            problems.append(str(exc))
    if problems:
        for problem in problems:
            print(f"dryskill: {problem}", file=sys.stderr)
        raise SystemExit(2)
    return files


def _should_fail(reports, fail_level: Optional[Severity]) -> bool:
    if fail_level is None:
        return False
    return any(r.findings_at_or_above(fail_level) for r in reports)


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    files = _collect(args.paths)
    reports = [analyze_file(f) for f in files]
    fail_level = _level_from_label(args.fail_level)

    color = sys.stdout.isatty() and not args.no_color and args.format == "terminal"

    if args.format == "json":
        payload = {
            "skills": [r.to_json() for r in reports],
            "totals": {
                "skills": len(reports),
                "actions": sum(len(r.actions) for r in reports),
                "findings": sum(len(r.findings) for r in reports),
                "blocked": sum(1 for r in reports if r.verdict == "BLOCK"),
            },
            "dryskill_version": __version__,
        }
        print(json.dumps(payload, indent=2))
    elif args.format == "markdown":
        for i, r in enumerate(reports):
            if i:
                print()
                print("---")
                print()
            print(render_markdown(r))
    else:
        p = Painter(color)
        for r in reports:
            print(render_terminal(r, color=color))
            if r is not reports[-1]:
                print()
        if len(reports) > 1:
            print()
            print(render_summary(reports, color=color))

    return 1 if _should_fail(reports, fail_level) else 0


def run() -> None:
    try:
        sys.exit(main())
    except BrokenPipeError:  # pragma: no cover
        sys.exit(0)


if __name__ == "__main__":
    run()
