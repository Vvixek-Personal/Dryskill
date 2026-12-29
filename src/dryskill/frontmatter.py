"""A tiny, dependency-free YAML frontmatter parser.

Skills are Markdown files that begin with a YAML frontmatter block::

    ---
    name: deploy-app
    description: Deploys the app safely.
    version: 1.2.0
    tags:
      - deploy
      - ops
    ---

Full YAML is intentionally out of scope. dryskill supports the subset that
skill frontmatter actually uses: scalars, inline lists, and block lists of
scalars. Anything it cannot understand is reported instead of guessed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

__all__ = ["Frontmatter", "parse_frontmatter", "split_frontmatter"]

_FM_DELIM = re.compile(r"^---\s*$")
_LIST_ITEM = re.compile(r"^\s*-\s+(.*)$")


@dataclass
class Frontmatter:
    data: dict
    error: str | None
    raw: str


def split_frontmatter(text: str) -> tuple[str, str]:
    """Split a document into (frontmatter_block, body). Empty frontmatter if absent."""
    lines = text.splitlines()
    if not lines or not _FM_DELIM.match(lines[0]):
        return "", text
    for idx in range(1, len(lines)):
        if _FM_DELIM.match(lines[idx]):
            return "\n".join(lines[1:idx]), "\n".join(lines[idx + 1 :])
    # Opening delimiter never closed: treat whole file as body.
    return "", text


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def _parse_scalar(token: str) -> object:
    token = token.strip()
    if not token:
        return ""
    if token.lower() in ("true", "false"):
        return token.lower() == "true"
    if token.lower() in ("null", "~"):
        return None
    if token.startswith("[") and token.endswith("]"):
        inner = token[1:-1].strip()
        if not inner:
            return []
        return [_unquote(part) for part in inner.split(",") if part.strip()]
    if token.lstrip("+-").isdigit():
        return int(token)
    if re.fullmatch(r"-?\d+\.\d+", token):
        return float(token)
    return _unquote(token)


def parse_frontmatter(block: str) -> Frontmatter:
    """Parse the frontmatter subset. Sets ``error`` for unsupported constructs."""
    data: dict = {}
    error: str | None = None
    last_key: str | None = None

    for raw_line in block.splitlines():
        line = raw_line.rstrip()
        if not line.strip() or line.strip().startswith("#"):
            continue
        m = _LIST_ITEM.match(line)
        if m and last_key is not None:
            current = data.get(last_key)
            if isinstance(current, list):
                current.append(_parse_scalar(m.group(1)))
            else:
                error = error or f"list item outside a list near: {raw_line.strip()!r}"
            continue
        if ":" not in line:
            error = error or f"unparseable frontmatter line: {line.strip()!r}"
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()
        if not key or re.match(r"^\s", line):
            error = error or f"unparseable frontmatter line: {line.strip()!r}"
            continue
        if value == "":
            # Either an empty value or the start of a block list.
            data[key] = []
            last_key = key
        else:
            data[key] = _parse_scalar(value)
            last_key = key

    # Keys declared as block lists but with no items keep []; normalize empties.
    return Frontmatter(data=data, error=error, raw=block)
