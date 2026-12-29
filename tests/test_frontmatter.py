from dryskill.frontmatter import parse_frontmatter, split_frontmatter


def test_split_extracts_block_and_body():
    text = "---\nname: x\n---\n# Body\n"
    fm, body = split_frontmatter(text)
    assert fm == "name: x"
    assert body == "# Body"


def test_split_without_frontmatter():
    text = "# Just a doc\n"
    fm, body = split_frontmatter(text)
    assert fm == ""
    assert body == text


def test_split_unclosed_frontmatter_falls_back_to_body():
    text = "---\nname: x\nno closing delimiter"
    fm, body = split_frontmatter(text)
    assert fm == ""
    assert body == text


def test_parse_scalars():
    fm = parse_frontmatter("name: deploy\ndescription: 'Ship it'\nversion: 1.2\nenabled: true\n")
    assert fm.data["name"] == "deploy"
    assert fm.data["description"] == "Ship it"
    assert fm.data["version"] == 1.2
    assert fm.data["enabled"] is True
    assert fm.error is None


def test_parse_block_list():
    fm = parse_frontmatter("tags:\n  - ops\n  - deploy\n")
    assert fm.data["tags"] == ["ops", "deploy"]


def test_unbracketed_commas_stay_a_scalar():
    # YAML treats "Bash(git:*), Read" as one string, not a list. So do we.
    fm = parse_frontmatter("allowed-tools: Bash(git:*), Read\n")
    assert fm.data["allowed-tools"] == "Bash(git:*), Read"


def test_nested_map_is_reported_not_guessed():
    fm = parse_frontmatter("meta:\n  nested: true\n")
    assert fm.error is not None
    assert fm.data.get("meta") == []
