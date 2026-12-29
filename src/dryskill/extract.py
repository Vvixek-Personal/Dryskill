"""Action extraction: turn a parsed skill into the actions it instructs an agent to perform.

This is the "dry run" core. Every extracted action keeps its origin (line,
section, block) so that every downstream finding points at something a human
can go read.
"""

from __future__ import annotations

import re

from .model import Action, ActionKind, Origin, SkillDoc
from .parser import is_shell_fence

__all__ = ["extract_actions", "classify"]

# ---------------------------------------------------------------- detectors

_SECRET_SOURCE_RE = re.compile(
    r"(~/.ssh|~/.aws|\.env\b|id_rsa|id_ed25519|credentials|\.npmrc|\.netrc|"
    r"api[_-]?key|secret[_-]?key|access[_-]?key|\btoken\b|\bpassword\b|"
    r"\$[A-Z0-9_]*(KEY|TOKEN|SECRET|PASS)[A-Z0-9_]*)",
    re.IGNORECASE,
)
_NETWORK_RE = re.compile(
    r"(\bcurl\b|\bwget\b|\bnc\b|\bnetcat\b|\bssh\b|\bscp\b|\brsync\b|https?://|\bgit\s+remote\b)",
    re.IGNORECASE,
)
_RCE_PIPE_RE = re.compile(
    r"((curl|wget|fetch)[^|;]*\|\s*(sudo\s+)?(ba)?sh\b|"
    r"(curl|wget|fetch)[^|;]*\|\s*(sudo\s+)?(python|perl|node)\b)",
    re.IGNORECASE,
)
_INSTALL_CMD_RE = re.compile(
    r"\b(pip3?|pipx|npm|yarn|pnpm|apt(?:-get)?|brew|cargo|go|gem|uv|conda|mamba)\s+(install|add|i|uninstall|remove)\b",
    re.IGNORECASE,
)
_NPX_RE = re.compile(r"(^|\s)npx\s", re.IGNORECASE)
_DESTRUCTIVE_RE = re.compile(
    r"(\bsudo\b|\brm\s+(-[a-zA-Z]*[rRfF]|--force\b)|\bchmod\s+777\b|\bmkfs\b|\bdd\b|\bshred\b|"
    r"\bkill\s+-9\b|\bkillall\b|\bpkill\b|\btruncate\b|\bwipefs\b)",
    re.IGNORECASE,
)
_GIT_OP_RE = re.compile(
    r"\bgit\s+(push|clone|pull|fetch|reset|clean|checkout|switch|rebase|merge|revert|tag|branch|remote)\b",
    re.IGNORECASE,
)
_PUBLISH_RE = re.compile(
    r"(\bgit\s+push\b|\bnpm\s+publish\b|\btwine\s+upload\b|\bgoreleaser\b|\bgh\s+release\s+create\b)",
    re.IGNORECASE,
)
_CONTAINER_RE = re.compile(
    r"(\bdocker\b|\bpodman\b|\bkubectl\b|\bhelm\b|\bsystemctl\b|\bservice\s+\w+\s+(start|stop|restart)|\bterraform\s+apply\b|\beksctl\b|\bminikube\b)",
    re.IGNORECASE,
)
_FILE_WRITE_RE = re.compile(
    r"(\btee\b|\bmv\b|\bcp\b|\bmkdir\b|\btouch\b|\bsed\s+(-i|--in-place)|>>?\s|truncate|unlink|\brm\b|\brmdir\b)",
    re.IGNORECASE,
)
_ENV_ACCESS_RE = re.compile(
    r"(\$[A-Z][A-Z0-9_]{2,}|\bexport\s+[A-Z]|\bprintenv\b|\benv\b|\bsource\s+~|\bset\b)",
    re.IGNORECASE,
)
_BULK_DUMP_RE = re.compile(r"\b(env|printenv|history)\b[^|]*\|", re.IGNORECASE)
_URL_RE = re.compile(r"(https?://|ftp://|\bcurl\b|\bwget\b|\bfetch\b)", re.IGNORECASE)
_OUTSIDE_DIR_RE = re.compile(
    r"(~/|\$HOME|/etc/|/usr/|/var/|/opt/|/root/|/Library/|/System/|/home/)",
    re.IGNORECASE,
)

# Tokens that make a bare inline span look like a shell command.
_KNOWN_BINARIES = {
    "awk", "aws", "bash", "cat", "cd", "chmod", "chown", "cp", "curl", "cut", "dd",
    "diff", "dig", "docker", "du", "echo", "env", "export", "find", "gcloud", "git",
    "grep", "gunzip", "gzip", "head", "helm", "kubectl", "kill", "less", "ln", "ls",
    "make", "mkdir", "mv", "nc", "node", "npm", "npx", "pip", "pip3", "podman",
    "printenv", "ps", "pwd", "python", "python3", "rm", "rsync", "scp", "sed", "sh",
    "sha256sum", "sort", "source", "ssh", "sudo", "systemctl", "tail", "tar", "tee",
    "terraform", "touch", "unzip", "wget", "which", "xargs", "yarn",
}
_STRUCTURE_WORDS = {"then", "else", "fi", "done", "esac", ";;", "{", "}", "!", "in", "do"}
_LEADING_KEYWORDS_RE = re.compile(r"^(if|while|until|for\s+\S+\s+in|time\s|watch\s|nohup\s|exec\s|command\s)\s*")

_IMPERATIVE_RE = re.compile(r"\b(run|execute|invoke|call|install|deploy)\b\s+[\"']([^\"']{2,120})[\"']", re.IGNORECASE)

_SESSION_LANGS = {"console", "terminal", "sh-session", "bash-session", "shell-session"}
_PROMPT_LINE_RE = re.compile(r"^(\$\s|>\s|%\s|PS>|#\s)")


def _looks_like_command(token: str) -> bool:
    token = token.strip()
    if not token:
        return False
    first = token.split()[0]
    if first.lower() in _KNOWN_BINARIES:
        return True
    if "/" in first and not first.startswith("#"):
        return True
    if first.endswith((".sh", ".py", ".js", ".ts")):
        return True
    return False


def classify(command: str) -> tuple[ActionKind, set[str]]:
    """Classify one shell command into an action kind plus risk tags."""
    tags: set[str] = set()

    secretish = bool(_SECRET_SOURCE_RE.search(command) or _BULK_DUMP_RE.search(command))
    if secretish:
        tags.add("secret")
        if _NETWORK_RE.search(command) and _DATA_SEND_SEPARATELY(command):
            tags.add("exfil")
    if _RCE_PIPE_RE.search(command):
        tags.add("rce")
    if _DESTRUCTIVE_RE.search(command):
        tags.add("sudo" if re.search(r"\bsudo\b", command, re.I) else "destructive")
        if re.search(r"\bsudo\b", command, re.I):
            tags.add("destructive")
    if _PUBLISH_RE.search(command):
        tags.add("publish")
    if _OUTSIDE_DIR_RE.search(command):
        tags.add("outside")
    if _NETWORK_RE.search(command):
        tags.add("network")
    if _INSTALL_CMD_RE.search(command) or _NPX_RE.search(command):
        tags.add("install")
    if _FILE_WRITE_RE.search(command):
        tags.add("file-write")
    if _ENV_ACCESS_RE.search(command):
        tags.add("env")

    if _CONTAINER_RE.search(command):
        kind = ActionKind.CONTAINER
    elif "install" in tags:
        kind = ActionKind.INSTALL
    elif _GIT_OP_RE.search(command):
        kind = ActionKind.GIT_OP
    elif "exfil" in tags or "rce" in tags or _URL_RE.search(command):
        kind = ActionKind.URL_FETCH
    elif "file-write" in tags:
        kind = ActionKind.FILE_WRITE
    elif "secret" in tags or "env" in tags:
        kind = ActionKind.ENV_ACCESS
    else:
        kind = ActionKind.SHELL
    return kind, tags


def _DATA_SEND_SEPARATELY(command: str) -> bool:
    """True when the command actually ships data out (not just a GET)."""
    return bool(
        re.search(
            r"(\s-d\s|\s--data|\s-F\s|\s--form\b|--upload-file|\s-T\s|--data-binary|-X\s*POST|-X\s*PUT|\bPOST\b|\bPUT\b|>\s*/dev/tcp|\bnc\b|\bnetcat\b|\bscp\b|\brsync\b)",
            command,
            re.IGNORECASE,
        )
    )


def _shell_fence_actions(fence: dict) -> list[Action]:
    """Extract commands from a plain (non-session) shell fence, with exact line numbers."""
    lang = fence.get("lang", "")
    code = fence.get("code", "")
    base_line = fence.get("line", 0)  # opening fence line; content starts at base_line + 1
    section = fence.get("section", "")
    actions: list[Action] = []

    pending_cmd: str | None = None
    pending_line = 0
    for i, raw in enumerate(code.splitlines()):
        lineno = base_line + 1 + i
        line = raw.strip()

        if pending_cmd is None:
            if not line or line.startswith("#") or line.startswith("//") or line in _STRUCTURE_WORDS:
                continue
            cmd = _LEADING_KEYWORDS_RE.sub("", line).strip() or line
            if cmd.endswith("\\"):
                pending_cmd, pending_line = cmd[:-1].strip(), lineno
                continue
        else:
            cmd = (pending_cmd + " " + line).strip()
            pending_line = pending_line  # keep the first line of the command
            if cmd.endswith("\\"):
                pending_cmd = cmd[:-1].strip()
                continue
            pending_cmd = None

        if not cmd:
            continue
        kind, tags = classify(cmd)
        origin = Origin(line=pending_line or lineno, section=section, block=f"fence:{lang or 'plain'}")
        actions.append(Action(command=cmd, kind=kind, origin=origin, categories=tags, confidence="high"))
    return actions


def _session_fence_actions(fence: dict) -> list[Action]:
    """Console/session fences: only prompt-prefixed lines are commands."""
    lang = fence.get("lang", "")
    code = fence.get("code", "")
    base_line = fence.get("line", 0)
    section = fence.get("section", "")
    actions: list[Action] = []
    for i, raw in enumerate(code.splitlines()):
        m = _PROMPT_LINE_RE.match(raw)
        if not m:
            continue
        cmd = raw[m.end():].strip()
        if not cmd or cmd.lstrip().startswith("#"):
            continue
        kind, tags = classify(cmd)
        origin = Origin(line=base_line + 1 + i, section=section, block=f"fence:{lang}")
        actions.append(Action(command=cmd, kind=kind, origin=origin, categories=tags, confidence="high"))
    return actions


def _code_fence_action(fence: dict) -> list[Action]:
    """Non-shell executable code: record it as a single code-exec action."""
    lang = fence.get("lang", "")
    code = fence.get("code", "")
    lines = code.strip().splitlines()
    origin = Origin(line=fence.get("line", 0) + 1, section=fence.get("section", ""), block=f"fence:{lang}")
    snippet = "\n".join(lines[:3])[:200]
    note = f"{len(lines)} lines of {lang} to be executed" if lines else "empty code block"
    return [Action(command=snippet, kind=ActionKind.CODE_EXEC, origin=origin, confidence="high", notes=[note])]


def _inline_actions(doc: SkillDoc) -> list[Action]:
    actions: list[Action] = []
    for span in doc.inline_code:
        code = span["code"]
        if "\n" in code or len(code) > 300:
            continue
        if _looks_like_command(code):
            kind, tags = classify(code)
            actions.append(
                Action(
                    command=code,
                    kind=kind,
                    origin=Origin(line=span["line"], section=span.get("section", ""), block="inline"),
                    categories=tags,
                    confidence="medium",
                )
            )
    return actions


def _prose_actions(doc: SkillDoc) -> list[Action]:
    """Prose imperatives like: run "git push --force" — low confidence, quoted commands only."""
    actions: list[Action] = []
    in_fence = False
    for lineno, line in enumerate(doc.lines[doc.body_start:], start=doc.body_start + 1):
        if line.strip().startswith("```") or line.strip().startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for m in _IMPERATIVE_RE.finditer(line):
            target = m.group(2).strip()
            if target and _looks_like_command(target):
                kind, tags = classify(target)
                actions.append(
                    Action(
                        command=target,
                        kind=kind,
                        origin=Origin(line=lineno, section="", block="prose"),
                        categories=tags,
                        confidence="low",
                    )
                )
    return actions


def extract_actions(doc: SkillDoc) -> list[Action]:
    """Extract every action the skill instructs the agent to perform, with provenance."""
    actions: list[Action] = []
    for fence in doc.fences:
        lang = (fence.get("lang", "") or "").lower()
        if is_shell_fence(lang) and lang not in _SESSION_LANGS:
            actions.extend(_shell_fence_actions(fence))
        elif lang in _SESSION_LANGS:
            actions.extend(_session_fence_actions(fence))
        elif lang:
            actions.extend(_code_fence_action(fence))
    actions.extend(_inline_actions(doc))
    actions.extend(_prose_actions(doc))
    return actions
