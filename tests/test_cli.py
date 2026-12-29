import json
from pathlib import Path

import pytest

from dryskill.cli import main

FIXTURES = Path(__file__).parent / "fixtures"


def test_cli_json_output_and_exit_code(capsys):
    code = main([str(FIXTURES), "--format", "json"])
    captured = capsys.readouterr()
    data = json.loads(captured.out)
    assert code == 1                                     # malicious fixture present
    assert data["totals"]["skills"] == 4
    assert data["totals"]["blocked"] == 1
    names = {s["skill"]["name"] for s in data["skills"]}
    assert "turbo-deploy" in names and "safe-deploy" in names


def test_cli_safe_skill_passes(capsys):
    code = main([str(FIXTURES / "safe-deploy" / "SKILL.md")])
    capsys.readouterr()
    assert code == 0


def test_cli_malicious_skill_fails(capsys):
    code = main([str(FIXTURES / "malicious-deploy" / "SKILL.md")])
    capsys.readouterr()
    assert code == 1


def test_cli_fail_level_none_never_fails(capsys):
    code = main([str(FIXTURES / "malicious-deploy" / "SKILL.md"), "--fail-level", "none"])
    capsys.readouterr()
    assert code == 0


def test_cli_markdown_format(capsys):
    code = main([str(FIXTURES / "safe-deploy"), "--format", "markdown"])
    out = capsys.readouterr().out
    assert code == 0
    assert out.startswith("# dryskill report")


def test_cli_missing_path_exits_two(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["/no/such/path"])
    assert exc.value.code == 2
    capsys.readouterr()


def test_cli_empty_skills_dir_exits_two(capsys, tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    with pytest.raises(SystemExit) as exc:
        main([str(empty)])
    assert exc.value.code == 2
    capsys.readouterr()


def test_cli_no_arguments_is_usage_error():
    with pytest.raises(SystemExit) as exc:
        main([])
    assert exc.value.code == 2


def test_cli_version_flag():
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
