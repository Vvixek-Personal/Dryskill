"""Analysis orchestration: parse -> extract actions -> run rules -> report."""

from __future__ import annotations

from pathlib import Path

from .extract import extract_actions
from .model import SkillReport
from .parser import parse_skill_file, parse_skill_text
from .rules import run_rules

__all__ = ["analyze_text", "analyze_file", "discover_skill_files", "DiscoveryError"]

SKILL_FILENAMES = ("SKILL.md", "AGENTS.md", "skill.md", "agents.md")


class DiscoveryError(ValueError):
    """Raised when no skill file can be located under a path."""


def analyze_text(text: str, path: Path | None = None) -> SkillReport:
    """Analyze skill Markdown given as a string."""
    doc = parse_skill_text(text, path=path)
    actions = extract_actions(doc)
    findings = run_rules(doc, actions)
    return SkillReport(doc=doc, actions=actions, findings=findings)


def analyze_file(path: Path) -> SkillReport:
    """Analyze one skill file from disk."""
    return analyze_text(path.read_text(encoding="utf-8", errors="replace"), path=path)


def discover_skill_files(root: Path) -> list[Path]:
    """Resolve a user-supplied path into skill files to analyze.

    * a file          -> itself
    * a skill dir     -> its SKILL.md / AGENTS.md
    * a skills dir    -> one SKILL.md per immediate subdirectory (e.g.
                         ~/.claude/skills)
    """
    root = Path(root)
    if root.is_file():
        return [root]
    if not root.is_dir():
        raise DiscoveryError(f"not a file or directory: {root}")

    for filename in SKILL_FILENAMES:
        if (root / filename).is_file():
            return [root / filename]

    found: list[Path] = []
    for child in sorted(root.iterdir(), key=lambda p: p.name):
        if not child.is_dir():
            continue
        for filename in SKILL_FILENAMES:
            if (child / filename).is_file():
                found.append(child / filename)
                break
    if not found:
        raise DiscoveryError(
            f"no SKILL.md/AGENTS.md found in {root} or its immediate subdirectories"
        )
    return found
