"""dryskill — dry-run your AI agent skills.

Analyze a SKILL.md before installing it: see the action plan the skill would
give your agent, with every risky step flagged, sourced, and fixed.

Library use::

    from dryskill import analyze_file, analyze_text

    report = analyze_file(Path("SKILL.md"))
    print(report.verdict, report.counts)
"""

from .engine import DiscoveryError, analyze_file, analyze_text, discover_skill_files
from .model import (
    Action,
    ActionKind,
    Finding,
    Origin,
    SEVERITY_ORDER,
    Severity,
    SkillDoc,
    SkillReport,
)
from .rules import RULEBOOK

__version__ = "1.0.0"

__all__ = [
    "analyze_file",
    "analyze_text",
    "discover_skill_files",
    "DiscoveryError",
    "RULEBOOK",
    "SkillReport",
    "SkillDoc",
    "Action",
    "ActionKind",
    "Origin",
    "Finding",
    "Severity",
    "SEVERITY_ORDER",
    "__version__",
]
