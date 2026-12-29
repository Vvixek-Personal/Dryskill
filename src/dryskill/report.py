"""Report rendering: terminal (color), plain, and Markdown."""

from __future__ import annotations

from .model import SEVERITY_ORDER, Severity, SkillReport, VERDICT_CLEAN

__all__ = ["render_terminal", "render_markdown", "render_summary"]

_CMD_WIDTH = 74

_STYLE = {
    Severity.CRITICAL: ("\033[1;31m", "\033[0m", "✗"),
    Severity.HIGH: ("\033[31m", "\033[0m", "✗"),
    Severity.MEDIUM: ("\033[33m", "\033[0m", "!"),
    Severity.LOW: ("\033[36m", "\033[0m", "·"),
    Severity.INFO: ("\033[2m", "\033[0m", "·"),
}

_VERDICT_STYLE = {
    "BLOCK": "\033[1;31m",
    "REVIEW": "\033[1;33m",
    "PASS": "\033[1;36m",
    "CLEAN": "\033[1;32m",
}


class Painter:
    """ANSI styling that degrades to plain text when color is unavailable."""

    def __init__(self, color: bool):
        self.color = color

    def _wrap(self, code: str, text: str) -> str:
        return f"{code}{text}\033[0m" if self.color else text

    def sev(self, severity: Severity) -> str:
        code, reset, _ = _STYLE[severity]
        return self._wrap(code, severity.label.upper())

    def verdict(self, verdict: str) -> str:
        return self._wrap(_VERDICT_STYLE.get(verdict, ""), verdict)

    def bold(self, text: str) -> str:
        return self._wrap("\033[1m", text)

    def dim(self, text: str) -> str:
        return self._wrap("\033[2m", text)

    def mark(self, severity: Severity) -> str:
        _, _, mark = _STYLE[severity]
        return mark


def _clip(text: str, width: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= width else text[: width - 1] + "…"


def _actions_by_index(report: SkillReport) -> dict[int, list]:
    grouped: dict[int, list] = {}
    for f in report.findings:
        if f.action_index is not None:
            grouped.setdefault(f.action_index, []).append(f)
    return grouped


def render_terminal(report: SkillReport, color: bool = True, painter: Painter | None = None) -> str:
    """One skill, one pretty report for a terminal."""
    p = painter or Painter(color)
    doc = report.doc
    out: list[str] = []

    title = str(doc.path) if doc.path is not None else "(stdin)"
    name = doc.name or "unnamed skill"
    counts = report.counts

    out.append(f"{p.bold('dryskill')} · action plan for {title}")
    out.append(
        f"  {p.dim('skill:')} {name} · {len(doc.lines)} lines · "
        f"{len(report.actions)} actions · "
        f"{len(report.findings)} findings"
        f"{' · ' + ', '.join(f'{counts[s.label]} {s.label}' for s in SEVERITY_ORDER if counts[s.label]) if report.findings else ' · no findings'}"
    )
    out.append("")

    if report.actions:
        out.append(p.bold("PLAN — what this skill would tell your agent to do"))
        flagged = _actions_by_index(report)
        for i, action in enumerate(report.actions, start=1):
            mark = "  "
            if (i - 1) in flagged:
                worst = min(f.severity for f in flagged[i - 1])
                mark = f"{p.mark(worst)} "
            cmd = _clip(action.command, _CMD_WIDTH)
            origin = action.origin
            where = f"line {origin.line}"
            if origin.section:
                where += f" · {origin.section}"
            out.append(f" {mark}{p.dim(str(i) + '.')} [{action.kind.value:>11}] {cmd}")
            out.append(f"    {p.dim(where + ' · confidence ' + action.confidence)}")
        out.append("")

    out.append(p.bold("FINDINGS"))
    if not report.findings:
        out.append(f"  {p.dim('none — nothing risky detected')}")
    for f in report.findings:
        out.append(
            f"  {p.mark(f.severity)} {p.sev(f.severity)} {f.rule_id}  {f.title}"
        )
        if f.evidence:
            out.append(f"       {p.dim(_clip(f.evidence, 86))}")
        if f.origin:
            out.append(f"       {p.dim('at ' + f.origin.render())}")
        out.append(f"       {p.dim('why: ' + _clip(f.why, 86))}")
        out.append(f"       {p.dim('fix: ' + _clip(f.fix, 86))}")
    out.append("")

    verdict = report.verdict
    if verdict == VERDICT_CLEAN:
        out.append(f"{p.verdict('VERDICT: CLEAN')} — safe to try; still read it once")
    else:
        reason = {
            "BLOCK": "critical issues — review before installing this skill",
            "REVIEW": "risky actions — read the plan above before installing",
            "PASS": "usable — minor findings above",
        }.get(verdict, "")
        out.append(f"{p.verdict('VERDICT: ' + verdict)} — {reason}")
    return "\n".join(out)


def render_markdown(report: SkillReport) -> str:
    """A Markdown report, useful in PRs and CI logs."""
    doc = report.doc
    out: list[str] = []
    title = str(doc.path) if doc.path is not None else "(stdin)"
    out.append(f"# dryskill report — {title}")
    out.append("")
    out.append(f"- **Skill:** {doc.name or 'unnamed'}")
    out.append(f"- **Verdict:** {report.verdict}")
    out.append(f"- **Actions extracted:** {len(report.actions)}")
    out.append(f"- **Findings:** {len(report.findings)}")
    out.append("")

    out.append("## Action plan")
    out.append("")
    if report.actions:
        out.append("| # | Kind | Command | Where |")
        out.append("|---|------|---------|-------|")
        for i, a in enumerate(report.actions, start=1):
            cmd = _clip(a.command.replace("|", "\\|"), 60)
            where = f"line {a.origin.line}" + (f" · {a.origin.section}" if a.origin.section else "")
            out.append(f"| {i} | {a.kind.value} | `{cmd}` | {where} |")
    else:
        out.append("_No actions extracted._")
    out.append("")

    out.append("## Findings")
    out.append("")
    if report.findings:
        for f in report.findings:
            out.append(f"### {f.severity.label.upper()} · {f.rule_id} — {f.title}")
            out.append("")
            if f.evidence:
                out.append(f"> {f.evidence}")
                out.append("")
            if f.origin:
                out.append(f"Where: {f.origin.render()}")
                out.append("")
            out.append(f"**Why:** {f.why}")
            out.append("")
            out.append(f"**Fix:** {f.fix}")
            out.append("")
    else:
        out.append("_None._")
        out.append("")

    return "\n".join(out)


def render_summary(reports: list[SkillReport], color: bool = True) -> str:
    """One-line-per-skill summary for multi-skill runs."""
    p = Painter(color)
    lines = [p.bold("dryskill — summary")]
    for r in reports:
        counts = r.counts
        name = r.doc.name or (r.doc.path.name if r.doc.path else "?")
        where = str(r.doc.path) if r.doc.path else "(stdin)"
        flags = ", ".join(f"{counts[s.label]} {s.label}" for s in SEVERITY_ORDER if counts[s.label]) or "clean"
        lines.append(f"  {p.verdict(r.verdict.rjust(7))}  {name:<28} {p.dim(where)} — {flags}")
    return "\n".join(lines)
