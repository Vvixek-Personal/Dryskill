"""Markdown structure parsing for skill files.

Parses a skill body into the pieces the analyzer cares about, with line-level
provenance: headings (section context), fenced code blocks, and inline code
spans. No Markdown rendering library is used - skills need only this subset.
"""

from __future__ import annotations

import re

from .frontmatter import parse_frontmatter, split_frontmatter
from .model import SkillDoc

from pathlib import Path
from typing import Optional

__all__ = ["parse_skill_text", "parse_skill_file", "is_shell_fence"]

_FM_DELIM = re.compile(r"^---\s*$")
_FENCE_RE = re.compile(r"^\s{0,3}(```+|~~~+)\s*(.*)$")
_HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
_INLINE_BACKTICK_PAIR = re.compile(r"(`+)([^`]+)\1")

_SHELL_LANGS = {
    "bash", "sh", "shell", "zsh", "console", "terminal", "shell-session",
    "sh-session", "bash-session", "fish", "powershell", "ps", "cmd", "bat",
}


def _inline_code_spans(line: str) -> list[str]:
    spans = []
    for m in _INLINE_BACKTICK_PAIR.finditer(line):
        code = m.group(2).strip()
        if code:
            spans.append(code)
    return spans


def _body_offset(lines: list[str]) -> int:
    """0-based index of the first body line (after the frontmatter block)."""
    if not lines or not _FM_DELIM.match(lines[0]):
        return 0
    for idx in range(1, len(lines)):
        if _FM_DELIM.match(lines[idx]):
            return idx + 1
    return 0


def parse_skill_text(text: str, path: Optional[Path] = None) -> SkillDoc:
    """Parse skill Markdown text into a SkillDoc.

    All line numbers stored on the doc (headings, fences, inline code,
    ``body_start``) are absolute 1-based lines of the whole file, so findings
    point at what a human sees in an editor.
    """
    lines = text.splitlines()
    fm_raw, _ = split_frontmatter(text)
    fm = parse_frontmatter(fm_raw) if fm_raw else None
    body_start = _body_offset(lines)

    headings: list[tuple[int, str, int]] = []
    fences: list[dict] = []
    inline_code: list[dict] = []

    current_section = ""
    in_fence: Optional[dict] = None
    fence_lines: list[str] = []
    fence_start = 0
    fence_lang = ""
    fence_marker = ""

    for lineno, raw_line in enumerate(lines[body_start:], start=body_start + 1):
        if in_fence is not None:
            fence_lines.append(raw_line)
            if raw_line.strip().startswith(fence_marker) and len(raw_line.strip()) >= 3:
                fences.append(
                    {
                        "lang": fence_lang,
                        "code": "\n".join(fence_lines[:-1]),
                        "line": fence_start,
                        "section": current_section,
                    }
                )
                in_fence = None
            continue

        fence_match = _FENCE_RE.match(raw_line)
        if fence_match:
            fence_marker = fence_match.group(1)[:3]
            fence_lang = (fence_match.group(2) or "").strip().split()[0] if fence_match.group(2).strip() else ""
            fence_start = lineno
            fence_lines = []
            in_fence = {}
            continue

        heading_match = _HEADING_RE.match(raw_line)
        if heading_match:
            level = len(heading_match.group(1))
            title = heading_match.group(2).strip()
            headings.append((level, title, lineno))
            current_section = title
            continue

        for code in _inline_code_spans(raw_line):
            inline_code.append({"code": code, "line": lineno, "section": current_section})

    return SkillDoc(
        path=path,
        text=text,
        frontmatter=(fm.data if fm else {}),
        frontmatter_raw=fm_raw,
        frontmatter_error=(fm.error if fm else None),
        headings=headings,
        fences=fences,
        inline_code=inline_code,
        lines=lines,
        body_start=body_start,
    )


def parse_skill_file(path: Path) -> SkillDoc:
    """Parse a skill file from disk."""
    return parse_skill_text(path.read_text(encoding="utf-8", errors="replace"), path=path)


def is_shell_fence(lang: str) -> bool:
    return (lang or "").lower() in _SHELL_LANGS
