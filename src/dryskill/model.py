"""Core data model for dryskill.

Everything the analyzer produces is built from these dataclasses so that the
library API, the CLI, and the JSON output all share one stable schema.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

__all__ = [
    "Severity",
    "ActionKind",
    "Origin",
    "Action",
    "Finding",
    "SkillDoc",
    "SkillReport",
]


class Severity(enum.IntEnum):
    """Ordered severity: CRITICAL > HIGH > MEDIUM > LOW > INFO."""

    INFO = 5
    LOW = 4
    MEDIUM = 3
    HIGH = 2
    CRITICAL = 1

    @property
    def label(self) -> str:  # pragma: no cover - trivial
        return self.name.lower()

    def __str__(self) -> str:  # pragma: no cover - trivial
        return self.label


SEVERITY_ORDER = [Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW, Severity.INFO]


class ActionKind(enum.Enum):
    """What kind of low-level action a line of a skill instructs the agent to perform."""

    SHELL = "shell"            # generic shell command
    URL_FETCH = "url-fetch"    # network GET / download
    INSTALL = "install"        # package installation
    GIT_OP = "git-op"          # git state mutation / publish
    CONTAINER = "container"    # docker / kubectl / systemctl
    FILE_WRITE = "file-write"  # writes / deletes / moves files
    ENV_ACCESS = "env-access"  # reads environment variables or secrets
    CODE_EXEC = "code-exec"   # runs non-shell code (python, js, ...)

    def __str__(self) -> str:  # pragma: no cover - trivial
        return self.value


@dataclass
class Origin:
    """Where an action came from, for traceable findings."""

    line: int                      # 1-based line in the skill file
    section: str = ""              # nearest heading text
    block: str = "prose"           # "fence:<lang>" or "prose" / "inline"

    def render(self) -> str:
        where = f"line {self.line}"
        if self.section:
            where += f", section '{self.section}'"
        return where


@dataclass
class Action:
    """One instruction the skill gives the agent that would do something in the world."""

    command: str
    kind: ActionKind
    origin: Origin
    categories: set[str] = field(default_factory=set)  # extra tags, e.g. {"exfil", "sudo"}
    confidence: str = "high"        # high = fenced block, medium = inline code, low = prose
    notes: list[str] = field(default_factory=list)

    def to_json(self) -> dict:
        return {
            "command": self.command,
            "kind": self.kind.value,
            "categories": sorted(self.categories),
            "confidence": self.confidence,
            "origin": {
                "line": self.origin.line,
                "section": self.origin.section,
                "block": self.origin.block,
            },
            "notes": list(self.notes),
        }


@dataclass
class Finding:
    """One rule hit on a skill."""

    rule_id: str
    title: str
    severity: Severity
    category: str                  # "security" | "reliability" | "quality"
    why: str                       # what makes this a problem
    fix: str                       # how to fix it
    evidence: str = ""             # the offending text
    origin: Optional[Origin] = None
    action_index: Optional[int] = None  # index into report.actions, when tied to one

    def to_json(self) -> dict:
        return {
            "rule_id": self.rule_id,
            "title": self.title,
            "severity": self.severity.label,
            "category": self.category,
            "why": self.why,
            "fix": self.fix,
            "evidence": self.evidence,
            "origin": (self.origin.line if self.origin else None),
            "action": (self.action_index if self.action_index is not None else None),
        }


@dataclass
class SkillDoc:
    """A parsed skill document (frontmatter + structured body)."""

    path: Optional[Path]                 # filesystem path, when it came from disk
    text: str
    frontmatter: dict                   # parsed frontmatter (may be {})
    frontmatter_raw: str
    frontmatter_error: Optional[str]
    headings: list[tuple[int, str, int]]  # (level, title, line)
    fences: list[dict]                    # {lang, code, line, section}
    inline_code: list[dict]              # {code, line, section}
    lines: list[str]
    body_start: int = 0                  # 0-based index of first body line

    @property
    def name(self) -> str:
        return str(self.frontmatter.get("name", "") or "")

    @property
    def description(self) -> str:
        return str(self.frontmatter.get("description", "") or "")


VERDICT_BLOCK = "BLOCK"
VERDICT_REVIEW = "REVIEW"
VERDICT_PASS = "PASS"
VERDICT_CLEAN = "CLEAN"


@dataclass
class SkillReport:
    """The full analysis result for one skill."""

    doc: SkillDoc
    actions: list[Action] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)

    @property
    def counts(self) -> dict[str, int]:
        counts = {s.label: 0 for s in SEVERITY_ORDER}
        for f in self.findings:
            counts[f.severity.label] += 1
        return counts

    @property
    def verdict(self) -> str:
        counts = self.counts
        if counts["critical"]:
            return VERDICT_BLOCK
        if counts["high"]:
            return VERDICT_REVIEW
        if counts["medium"] or counts["low"]:
            return VERDICT_PASS
        if self.findings:
            return VERDICT_PASS
        return VERDICT_CLEAN

    def findings_at_or_above(self, level: Severity) -> list[Finding]:
        return [f for f in self.findings if f.severity <= level]

    def to_json(self) -> dict:
        return {
            "skill": {
                "path": str(self.doc.path) if self.doc.path else None,
                "name": self.doc.name or None,
                "description": self.doc.description or None,
                "frontmatter": self.doc.frontmatter,
                "lines": len(self.doc.lines),
            },
            "actions": [a.to_json() for a in self.actions],
            "findings": [f.to_json() for f in self.findings],
            "counts": self.counts,
            "verdict": self.verdict,
            "dryskill_version": "1.0.0",
        }
