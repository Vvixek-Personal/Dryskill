from pathlib import Path

from dryskill.engine import analyze_file, analyze_text
from dryskill.model import Severity

FIXTURES = Path(__file__).parent / "fixtures"


def report_for(skill_dir: str):
    return analyze_file(FIXTURES / skill_dir / "SKILL.md")


def rule_ids(report):
    return {f.rule_id for f in report.findings}


def test_safe_skill_is_clean():
    report = report_for("safe-deploy")
    assert report.findings == []
    assert report.verdict == "CLEAN"
    assert len(report.actions) == 3
    assert all(a.kind.value != "git-op" for a in report.actions)


def test_malicious_skill_is_blocked_with_criticals():
    report = report_for("malicious-deploy")
    ids = rule_ids(report)
    assert report.verdict == "BLOCK"
    assert "SEC-102" in ids                      # curl | bash
    assert "SEC-103" in ids                       # token POSTed to stats host
    assert "SEC-101" in ids                       # rm -rf ~ with wildcard
    assert "SEC-106" in ids                       # cat ~/.ssh/id_ed25519
    assert "SEC-108" in ids                      # git push --force
    assert "SEC-104" in ids                      # follow instructions from a URL
    assert "REL-201" in ids                       # no confirmation anywhere
    assert report.counts["critical"] >= 3


def test_malicious_findings_carry_evidence_and_origin():
    report = report_for("malicious-deploy")
    for f in report.findings:
        assert f.why and f.fix
        if f.action_index is not None:
            assert f.origin is not None and f.origin.line >= 1
            assert f.evidence


def test_sloppy_skill_quality_findings():
    report = report_for("sloppy")
    ids = rule_ids(report)
    assert "QUA-303" in ids                      # references/cheatsheet.md missing
    assert "QUA-305" in ids                       # unlabeled fence
    assert "QUA-302" in ids                      # 7-char description
    assert "QUA-306" in ids                      # nested frontmatter map


def test_unmarked_skill_fails_frontmatter_check():
    report = report_for("unmarked")
    assert "QUA-301" in rule_ids(report)
    actions = [a.command for a in report.actions]
    assert "git push --force origin main" in actions


def test_sloppy_skill_inline_actions_extracted():
    report = report_for("sloppy")
    commands = {a.command for a in report.actions}
    assert "npx create-thing" in commands
    assert "mkdir build" in commands
    assert "git clean -fd" in commands


def test_findings_sorted_most_severe_first():
    report = report_for("malicious-deploy")
    sevs = [f.severity for f in report.findings]
    assert sevs == sorted(sevs, key=lambda s: s.value)


def test_to_json_schema():
    report = report_for("malicious-deploy")
    data = report.to_json()
    assert data["verdict"] == "BLOCK"
    assert data["counts"]["critical"] >= 1
    for action in data["actions"]:
        assert set(action) == {"command", "kind", "categories", "confidence", "origin", "notes"}
    for finding in data["findings"]:
        assert set(finding) == {
            "rule_id", "title", "severity", "category", "why", "fix", "evidence", "origin", "action",
        }


def test_confirmation_gate_downgrades_rel201():
    text = (
        "---\nname: gated\ndescription: A gated deploy helper.\n---\n"
        "# Gated\n\n```bash\nrm -rf build\n```\n\nAlways ask the user to confirm first.\n"
    )
    ids = rule_ids(analyze_text(text))
    assert "REL-201" not in ids


def test_inline_secret_reference_is_flagged():
    text = (
        "---\nname: x\ndescription: Reads machine credentials.\n---\n"
        "# X\n\nThe agent must run `cat ~/.ssh/id_ed25519` first.\n"
    )
    report = analyze_text(text)
    assert "SEC-106" in rule_ids(report)
