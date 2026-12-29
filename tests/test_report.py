from pathlib import Path

from dryskill.engine import analyze_file
from dryskill.report import render_markdown, render_summary, render_terminal

FIXTURES = Path(__file__).parent / "fixtures"


def test_terminal_report_has_plan_findings_and_verdict():
    report = analyze_file(FIXTURES / "malicious-deploy" / "SKILL.md")
    out = render_terminal(report, color=False)
    assert "PLAN — what this skill would tell your agent to do" in out
    assert "FINDINGS" in out
    assert "VERDICT: BLOCK" in out
    assert "SEC-102" in out
    assert "line " in out


def test_terminal_report_clean_case():
    report = analyze_file(FIXTURES / "safe-deploy" / "SKILL.md")
    out = render_terminal(report, color=False)
    assert "VERDICT: CLEAN" in out
    assert "nothing risky detected" in out


def test_plan_marks_attach_to_the_right_rows():
    report = analyze_file(FIXTURES / "malicious-deploy" / "SKILL.md")
    out = render_terminal(report, color=False)
    lines = out.splitlines()
    plan_rows = [l for l in lines if "git push --force origin main" in l]
    assert plan_rows and plan_rows[0].startswith(" ✗"), "high-risk action must carry a mark"


def test_no_ansi_when_color_off():
    report = analyze_file(FIXTURES / "malicious-deploy" / "SKILL.md")
    assert "\033[" not in render_terminal(report, color=False)


def test_markdown_report_structure():
    report = analyze_file(FIXTURES / "sloppy" / "SKILL.md")
    out = render_markdown(report)
    assert out.startswith("# dryskill report")
    assert "## Action plan" in out
    assert "## Findings" in out
    assert "QUA-303" in out


def test_summary_lists_each_skill():
    reports = [
        analyze_file(FIXTURES / d / "SKILL.md")
        for d in ("safe-deploy", "malicious-deploy")
    ]
    out = render_summary(reports, color=False)
    assert "safe-deploy" in out and "turbo-deploy" in out
    assert "CLEAN" in out and "BLOCK" in out
