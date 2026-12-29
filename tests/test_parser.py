from pathlib import Path

from dryskill.parser import parse_skill_text

FIXTURES = Path(__file__).parent / "fixtures"


def test_headings_and_absolute_lines():
    text = "---\nname: x\n---\n# Title\n\n## Section\ntext with `cmd`\n"
    doc = parse_skill_text(text)
    assert doc.body_start == 3          # 0-based: first body line is index 3
    assert [(h[1], h[2]) for h in doc.headings] == [("Title", 4), ("Section", 6)]
    assert doc.inline_code[0]["code"] == "cmd"
    assert doc.inline_code[0]["line"] == 7


def test_fence_extraction_with_lang_and_code():
    text = "# H\n\n```bash\ncd /tmp\nls -la\n```\n"
    doc = parse_skill_text(text)
    assert len(doc.fences) == 1
    fence = doc.fences[0]
    assert fence["lang"] == "bash"
    assert fence["code"] == "cd /tmp\nls -la"
    assert fence["line"] == 3
    assert fence["section"] == "H"


def test_unlabeled_fence_is_kept_with_empty_lang():
    text = "```\necho hi\n```\n"
    doc = parse_skill_text(text)
    assert doc.fences[0]["lang"] == ""


def test_tilde_fences_supported():
    text = "~~~python\nprint('x')\n~~~\n"
    doc = parse_skill_text(text)
    assert doc.fences[0]["lang"] == "python"


def test_no_frontmatter_means_body_starts_at_zero():
    doc = parse_skill_text("# Title\ntext\n")
    assert doc.body_start == 0
    assert doc.frontmatter == {}


def test_fixture_files_parse():
    for skill_dir in ("safe-deploy", "malicious-deploy", "sloppy", "unmarked"):
        doc = parse_skill_text((FIXTURES / skill_dir / "SKILL.md").read_text())
        assert doc.headings, skill_dir
