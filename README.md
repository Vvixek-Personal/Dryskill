<p align="center">
  <img width="100%" src="https://capsule-render.vercel.app/api?type=waving&height=190&section=header&color=0%3A1E1B4B%2C100%3A2563EB&text=Dryskill&fontSize=52&fontColor=FFFFFF&fontAlignY=38&desc=Inspect%20an%20AI-agent%20skill%20before%20you%20trust%20its%20instructions.&descAlignY=60&animation=fadeIn" alt="Dryskill banner">
</p>
<p align="center"><a href="https://github.com/Vvixek-Personal/Dryskill"><img src="https://img.shields.io/github/stars/Vvixek-Personal/Dryskill?style=flat-square&logo=github&label=stars" alt="GitHub stars"></a>
  <img src="https://img.shields.io/github/commit-activity/m/Vvixek-Personal/Dryskill?style=flat-square&logo=git&label=commit%20activity" alt="Monthly commit activity">
  <img src="https://img.shields.io/github/last-commit/Vvixek-Personal/Dryskill?style=flat-square&logo=github&label=last%20updated" alt="Last commit">
  <a href="https://github.com/Vvixek-Personal/Dryskill">Repository</a> · <a href="https://github.com/Vvixek-Personal/Dryskill/issues">Issues and feedback</a>
</p>

<div align="center">

# Dryskill

### Inspect an AI-agent skill before you trust its instructions.

**Vivek Singh · Glow Labs**

</div>

---

## Overview

**Dryskill** is an offline static analyzer for AI-agent skill files. It reads <code>SKILL.md</code> and <code>AGENTS.md</code> documents, extracts commands and action-like instructions, and flags patterns that may deserve human review before a skill is installed or used.

It is designed as a pre-install inspection report: show the actions a skill appears to ask an agent to perform, identify where those instructions occur and make risky patterns easier to review.

## At a glance

| Detail | Value |
|---|---|
| Language | Python 3.10+ |
| Interface | CLI and Python library |
| Input | Skill files, directories and skill collections |
| Output | Terminal, Markdown or JSON |
| Runtime dependencies | None — Python standard library only |
| Network access | Not required |
| Version | 1.0.0 |
| License | MIT |

## What it detects

The current rule set includes 16 deterministic checks across security, reliability and skill quality. Examples include:

- Downloading remote code and piping it directly into a shell or interpreter.
- Possible transmission of environment variables or credential-like files.
- Destructive commands and writes outside a project directory.
- Reading secret files, installing packages or publishing to a remote.
- Instructions to fetch and follow remote content.
- Risky actions without an explicit confirmation gate.
- Missing skill metadata, broken local references and oversized content.

Findings include a rule ID, severity, evidence, explanation and source location. The analyzer does not decide whether a workflow is malicious; it identifies patterns that a person should assess in context.

## Quick start

### Install from source

~~~bash
git clone https://github.com/Vvixek-Personal/dryskill.git
cd dryskill
python -m pip install -e .
~~~

### Inspect a skill

~~~bash
dryskill path/to/SKILL.md
~~~

### Inspect a directory of skills

~~~bash
dryskill ~/.claude/skills
~~~

You can also run directly from a checkout:

~~~bash
PYTHONPATH=src python -m dryskill.cli examples/server-setup-risky
~~~

## CLI usage

~~~text
dryskill PATH [PATH ...] [--format {terminal,markdown,json}]
         [--fail-level {critical,high,medium,low,info,none}]
         [--no-color] [--version]
~~~

### Output formats

| Format | Use |
|---|---|
| <code>terminal</code> | Human-readable local review |
| <code>markdown</code> | Reports for pull requests and CI logs |
| <code>json</code> | Structured output for scripts and tooling |

### Failure thresholds and exit codes

The default failure threshold is <code>high</code>. Use <code>--fail-level</code> to choose a different threshold.

| Exit code | Meaning |
|---:|---|
| 0 | No finding reached the configured failure level |
| 1 | At least one finding reached the configured failure level |
| 2 | Usage or skill-discovery error |

Examples:

~~~bash
dryskill ./skills --format markdown --fail-level high
dryskill ./skills --format json
dryskill ./skills --fail-level critical
~~~

## How analysis works

1. Parse Markdown and supported frontmatter.
2. Extract action-like instructions and their source locations.
3. Run deterministic security, reliability and quality rules.
4. Build a terminal, Markdown or JSON report.

Commands in recognized fenced code blocks receive higher extraction confidence than inline code or inferred imperative prose. The report keeps source locations visible so a reviewer can inspect the surrounding instructions.

## Python API

The package exposes programmatic functions including <code>analyze_file</code>, <code>analyze_text</code> and <code>discover_skill_files</code>.

~~~python
from pathlib import Path
from dryskill import analyze_file

report = analyze_file(Path("SKILL.md"))
print(report.verdict)
print(report.counts)
~~~

## Development

Python 3.10 or newer is required. Runtime dependencies remain at zero. Install the development extra and run the test suite:

~~~bash
python -m pip install -e ".[dev]"
python -m pytest
~~~

Build distribution artifacts with:

~~~bash
python -m pip install build
python -m build
~~~

## CI

The repository includes a GitHub Actions workflow at <code>.github/workflows/ci.yml</code>. It tests supported Python versions, checks the bundled example skills, runs a self-check and builds the wheel and source distribution.

## Safety model and limitations

Dryskill is a **static review aid**, not a sandbox, malware scanner or proof that a skill is safe.

- It never executes extracted commands.
- It does not fetch remote URLs.
- It can miss obfuscated commands, indirect execution, unsupported syntax and novel patterns.
- It can flag safe commands when their text matches a risk pattern.
- A clean result is not a safety certification.

Review the original skill, understand its permissions and use a restricted environment when testing untrusted instructions. See [SECURITY.md](SECURITY.md) for reporting security issues.

## Documentation

- [Rule catalogue](docs/RULES.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Changelog](CHANGELOG.md)
- [Contributing](CONTRIBUTING.md)
- [Support](SUPPORT.md)

---

## Connect with me

- **Developer:** Vivek Singh
- **Studio:** Glow Labs
- **GitHub:** [@Vvixek-Personal](https://github.com/Vvixek-Personal)
- **Project:** [Dryskill](https://github.com/Vvixek-Personal/Dryskill)

_Released under the [MIT License](LICENSE)._

