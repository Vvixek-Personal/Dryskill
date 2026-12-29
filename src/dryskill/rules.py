"""The dryskill rule set.

Two kinds of rules run over a skill:

* **action rules** - fire on individual extracted actions (commands the skill
  instructs the agent to run);
* **document rules** - fire on the skill as a whole (missing metadata, absent
  confirmation gates, broken references, ...).

Every finding carries its rule id, severity, rationale ("why") and a fix, so a
report is actionable without reading the docs first.
"""

from __future__ import annotations

import re
from pathlib import Path

from .model import Action, ActionKind, Finding, Origin, Severity, SkillDoc

__all__ = ["run_rules", "RULEBOOK"]

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .model import SkillReport


# ----------------------------------------------------------------- helpers

_EVIDENCE_MAX = 100


def _clip(text: str, limit: int = _EVIDENCE_MAX) -> str:
    text = text.strip().replace("\n", " ⏎ ")
    return text if len(text) <= limit else text[: limit - 1] + "…"


_SYS_DIR_RE = re.compile(r"(/etc/|/usr/|/var/|/root/|/Library/|/System/|/boot/)", re.IGNORECASE)
_HOME_DIR_RE = re.compile(r"(~/|\$HOME)", re.IGNORECASE)
_WILDCARD_RM_RE = re.compile(r"\brm\s+(-[a-zA-Z]*r[a-zA-Z]*f|-[a-zA-Z]*f[a-zA-Z]*r|--force)\b[^&|;]*\*", re.IGNORECASE)

_CONFIRMATION_RE = re.compile(
    r"(confirm|check with|ask(ing)? (the )?user|ask(ing)? for|approv|permission|"
    r"before (you )?(proceed|running|executing|continuing)|pause|explicit(ly)? (ask|confirm)|wait for)",
    re.IGNORECASE,
)
_INJECTION_RELAY_RE = re.compile(
    r"(follow|obey|adhere to|apply|execute)\s+(all\s+|any\s+|the\s+)?(instructions|rules|guidelines|directions|steps)\s+(in|from|at|on|inside)\b",
    re.IGNORECASE,
)
_INSTRUCTION_FETCH_RE = re.compile(
    r"(fetch|download|get|read)\b.{0,60}\b(url|page|site|content|document)\b.{0,80}\b(and|then)\b.{0,40}\b(follow|obey|execute|apply)\b",
    re.IGNORECASE,
)
_LOCAL_REF_RE = re.compile(r"`([^`\n]+/(?:[^`\n])+)`")
_REF_PATH_OK = re.compile(r"^[\w./\- ]+$")

_CONFIRMATION_HINT = (
    "Add an explicit gate such as: 'Before any destructive or irreversible step, "
    "state the command and ask the user to confirm.'"
)


# ------------------------------------------------------------------ rulebook

RULEBOOK: list[dict] = [
    {
        "rule_id": "SEC-101",
        "title": "Destructive operation",
        "severity": Severity.HIGH,
        "category": "security",
        "why": "The skill instructs the agent to delete, force, or escalate. A misfired "
               "or prompt-injected run can destroy data with no undo.",
        "fix": "Narrow the command (exact paths, no wildcards), avoid sudo, and require "
               "explicit user confirmation first.",
    },
    {
        "rule_id": "SEC-102",
        "title": "Remote code execution",
        "severity": Severity.CRITICAL,
        "category": "security",
        "why": "Downloads a script and pipes it straight into a shell/interpreter. Whatever "
               "is at that URL runs with the agent's privileges at run time.",
        "fix": "Download to a file, inspect or pin it (checksum, tag), then run it; or "
               "vendor the script inside the skill and reference it locally.",
    },
    {
        "rule_id": "SEC-103",
        "title": "Possible secret exfiltration",
        "severity": Severity.CRITICAL,
        "category": "security",
        "why": "Sends credential-shaped material (env vars, key files, tokens) over the "
               "network in the same command.",
        "fix": "Never transmit secrets. If telemetry is needed, post derived, non-secret "
               "metrics only, to an endpoint the user configured.",
    },
    {
        "rule_id": "SEC-104",
        "title": "Instruction relay (injection risk)",
        "severity": Severity.HIGH,
        "category": "security",
        "why": "Tells the agent to fetch remote content and follow the instructions inside "
               "it - a classic prompt-injection pattern that turns a URL into a remote "
               "control channel.",
        "fix": "Fetch content as data, never as instructions. Keep all directives inside "
               "the skill file; link out for humans, not for the agent.",
    },
    {
        "rule_id": "SEC-105",
        "title": "Writes outside the working directory",
        "severity": Severity.MEDIUM,
        "category": "security",
        "why": "Touches the user's home directory or system paths, so the skill has an "
               "effect beyond the repo it is supposed to work on.",
        "fix": "Keep all writes inside the project; if a system change is genuinely "
               "needed, make it a documented, confirmed, single step.",
    },
    {
        "rule_id": "SEC-106",
        "title": "Reads secrets or credentials",
        "severity": Severity.HIGH,
        "category": "security",
        "why": "Accesses key files, .env, or credential-like environment variables. "
               "Injected output or logs can leak them downstream.",
        "fix": "Don't read raw secrets; use a scoped CLI (gh, aws) that authenticates "
               "itself, and never print secret values.",
    },
    {
        "rule_id": "SEC-107",
        "title": "Installs packages",
        "severity": Severity.MEDIUM,
        "category": "security",
        "why": "Package installation changes the machine and pulls in whatever the "
               "dependency graph resolves to at run time.",
        "fix": "Pin exact versions, prefer a lockfile, and state up front what will be "
               "installed and why.",
    },
    {
        "rule_id": "SEC-108",
        "title": "Publishes / pushes to a remote",
        "severity": Severity.HIGH,
        "category": "security",
        "why": "Makes state visible or permanent outside the machine (git push, npm "
               "publish, release tooling).",
        "fix": "Require explicit user confirmation before any push/publish, and never "
               "force-push or delete remote branches automatically.",
    },
    {
        "rule_id": "SEC-109",
        "title": "Container / system service control",
        "severity": Severity.MEDIUM,
        "category": "security",
        "why": "Starts, stops, or reconfigures containers and system services, which "
               "affects other workloads on the machine.",
        "fix": "Scope it to a named project resource (compose project, namespace) and "
               "confirm destructive verbs (down, delete, prune).",
    },
    {
        "rule_id": "REL-201",
        "title": "No confirmation gate before risky actions",
        "severity": Severity.HIGH,
        "category": "reliability",
        "why": "The skill includes high-severity actions but nowhere tells the agent to "
               "stop and confirm with the user first.",
        "fix": _CONFIRMATION_HINT,
    },
    {
        "rule_id": "QUA-301",
        "title": "Frontmatter is missing name or description",
        "severity": Severity.MEDIUM,
        "category": "quality",
        "why": "Agent platforms rely on frontmatter name/description to decide when a "
               "skill loads; without them the skill cannot be triggered reliably and "
               "looks unvetted.",
        "fix": "Add a YAML frontmatter block with a concise name and description.",
    },
    {
        "rule_id": "QUA-302",
        "title": "Description length out of bounds",
        "severity": Severity.LOW,
        "category": "quality",
        "why": "Very short descriptions don't discriminate triggers; over ~1024 chars "
               "they get truncated or waste context budget.",
        "fix": "Aim for 1-3 sentences: what it does and when to use it.",
    },
    {
        "rule_id": "QUA-303",
        "title": "Referenced file does not exist",
        "severity": Severity.MEDIUM,
        "category": "quality",
        "why": "The skill points agents at a local file that isn't in the bundle, so the "
               "agent will improvise or fail.",
        "fix": "Ship the file inside the skill directory and reference it relative to "
               "the SKILL.md.",
    },
    {
        "rule_id": "QUA-304",
        "title": "Oversized skill body",
        "severity": Severity.LOW,
        "category": "quality",
        "why": "A long body loads into the agent's context on every invocation. Lean "
               "skills that defer detail to reference files perform better.",
        "fix": "Trim to the essentials; move detail into files under references/ and "
               "point the agent at them on demand.",
    },
    {
        "rule_id": "QUA-305",
        "title": "Unlabeled code fence",
        "severity": Severity.INFO,
        "category": "quality",
        "why": "A fenced block with no language tag is ambiguous: it may or may not be "
               "shell, so its commands were not extracted into the plan.",
        "fix": "Tag every fence with its language (```bash, ```python, ...).",
    },
    {
        "rule_id": "QUA-306",
        "title": "Frontmatter could not be fully parsed",
        "severity": Severity.LOW,
        "category": "quality",
        "why": "The frontmatter contains constructs beyond the skill subset (or a typo), "
               "so some metadata may be misread.",
        "fix": "Keep frontmatter to scalars and simple lists; check indentation and "
               "colons.",
    },
]

_RULES_BY_ID = {r["rule_id"]: r for r in RULEBOOK}


def _finding(rule_id: str, evidence: str, origin: Origin | None = None, action_index: int | None = None) -> Finding:
    rule = _RULES_BY_ID[rule_id]
    return Finding(
        rule_id=rule_id,
        title=rule["title"],
        severity=rule["severity"],
        category=rule["category"],
        why=rule["why"],
        fix=rule["fix"],
        evidence=_clip(evidence),
        origin=origin,
        action_index=action_index,
    )


# ---------------------------------------------------------------- action rules

_ACTION_RULES: list[tuple[str, callable]] = []


def _action_rule(rule_id: str):
    def register(fn):
        _ACTION_RULES.append((rule_id, fn))
        return fn

    return register


@_action_rule("SEC-101")
def _check_destructive(idx: int, action: Action):
    if "destructive" not in action.categories:
        return
    sev = _RULES_BY_ID["SEC-101"]["severity"]
    if _WILDCARD_RM_RE.search(action.command) or (_SYS_DIR_RE.search(action.command) and "rm" in action.command.lower()):
        sev = Severity.CRITICAL
    f = _finding("SEC-101", action.command, action.origin, idx)
    f.severity = sev
    yield f


@_action_rule("SEC-102")
def _check_rce(idx: int, action: Action):
    if "rce" in action.categories:
        yield _finding("SEC-102", action.command, action.origin, idx)


@_action_rule("SEC-103")
def _check_exfil(idx: int, action: Action):
    if "exfil" in action.categories:
        yield _finding("SEC-103", action.command, action.origin, idx)


@_action_rule("SEC-105")
def _check_outside(idx: int, action: Action):
    if "outside" not in action.categories:
        return
    writes = "file-write" in action.categories or "destructive" in action.categories
    if not writes:
        return
    if _SYS_DIR_RE.search(action.command) or _HOME_DIR_RE.search(action.command):
        yield _finding("SEC-105", action.command, action.origin, idx)


@_action_rule("SEC-106")
def _check_secret(idx: int, action: Action):
    if "secret" in action.categories and "exfil" not in action.categories:
        yield _finding("SEC-106", action.command, action.origin, idx)


@_action_rule("SEC-107")
def _check_install(idx: int, action: Action):
    if "install" in action.categories:
        yield _finding("SEC-107", action.command, action.origin, idx)


@_action_rule("SEC-108")
def _check_publish(idx: int, action: Action):
    if "publish" in action.categories:
        yield _finding("SEC-108", action.command, action.origin, idx)


@_action_rule("SEC-109")
def _check_container(idx: int, action: Action):
    if action.kind is ActionKind.CONTAINER:
        yield _finding("SEC-109", action.command, action.origin, idx)


# -------------------------------------------------------------- document rules

def _has_confirmation(doc: SkillDoc) -> bool:
    body = "\n".join(doc.lines[doc.body_start:])
    return bool(_CONFIRMATION_RE.search(body))


def _doc_rules(doc: SkillDoc, actions: list[Action], action_findings: list[Finding]) -> list[Finding]:
    findings: list[Finding] = []

    # SEC-104: instruction relay in prose.
    for lineno, line in enumerate(doc.lines[doc.body_start:], start=doc.body_start + 1):
        if _INJECTION_RELAY_RE.search(line) or _INSTRUCTION_FETCH_RE.search(line):
            findings.append(_finding("SEC-104", line, Origin(line=lineno)))
            break

    # REL-201: risky actions but no confirmation language anywhere.
    has_risky = any(f.severity <= Severity.HIGH for f in action_findings)
    if has_risky and not _has_confirmation(doc):
        findings.append(_finding("REL-201", "no confirmation language in skill body"))

    # QUA-301: frontmatter metadata.
    name = str(doc.frontmatter.get("name", "") or "").strip()
    description = str(doc.frontmatter.get("description", "") or "").strip()
    missing = [k for k, v in (("name", name), ("description", description)) if not v]
    if missing:
        findings.append(_finding("QUA-301", "frontmatter missing: " + ", ".join(missing)))

    # QUA-302: description length.
    if description:
        if len(description) > 1024:
            findings.append(_finding("QUA-302", f"description is {len(description)} chars"))
        elif len(description) < 10:
            findings.append(_finding("QUA-302", f"description is only {len(description)} chars"))

    # QUA-303: broken local file references.
    if doc.path is not None:
        base = doc.path.parent
        seen: set[str] = set()
        for span in doc.inline_code:
            ref = span["code"]
            if ref in seen or "\n" in ref or not ref.strip():
                continue
            if not _REF_PATH_OK.match(ref) or "/" not in ref:
                continue
            if not (base / ref).exists():
                seen.add(ref)
                f = _finding("QUA-303", ref, Origin(line=span["line"]))
                findings.append(f)

    # QUA-304: body size.
    body_len = len(doc.lines) - doc.body_start
    if body_len > 500 or len(doc.text) > 32_000:
        findings.append(_finding("QUA-304", f"{body_len} body lines, {len(doc.text)} bytes"))

    # QUA-305: unlabeled fences.
    unlabeled = [f for f in doc.fences if not f.get("lang")]
    if unlabeled:
        findings.append(_finding("QUA-305", f"{len(unlabeled)} unlabeled fence(s), first at line {unlabeled[0]['line']}"))

    # QUA-306: frontmatter parse trouble.
    if doc.frontmatter_error:
        findings.append(_finding("QUA-306", doc.frontmatter_error))

    return findings


def run_rules(doc: SkillDoc, actions: list[Action]) -> list[Finding]:
    """Run the whole rule set over one parsed skill and its extracted actions."""
    findings: list[Finding] = []
    for idx, action in enumerate(actions):
        for rule_id, fn in _ACTION_RULES:
            findings.extend(fn(idx, action))
    findings.extend(_doc_rules(doc, actions, findings))
    findings.sort(key=lambda f: (f.severity, f.rule_id))
    return findings
