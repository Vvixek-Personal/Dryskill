# Dryskill

**Review an AI-agent skill's action plan before you install it.**

`dryskill` is a lightweight, offline static analyzer for agent skill files. It reads a `SKILL.md` or `AGENTS.md`, extracts the commands and action-like instructions the skill contains, and highlights potentially dangerous or low-quality patterns before an AI agent is given the skill.

Think of it as a **pre-install inspection report for agent skills**: it helps you see what a skill may ask an agent to do, where those instructions appear, and what deserves human review.

[![CI](https://github.com/Vvixek-Personal/dryskill/actions/workflows/ci.yml/badge.svg)](https://github.com/Vvixek-Personal/dryskill/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![MIT License](https://img.shields.io/badge/license-MIT-2ea44f.svg)](LICENSE)
[![Runtime dependencies](https://img.shields.io/badge/runtime%20dependencies-0-success)](pyproject.toml)

---

## At a glance

| | Details |
|---|---|
| **Project** | dryskill |
| **Purpose** | Static security and quality review for AI-agent skills |
| **Language** | Python 3.10 or newer |
| **Interface** | Command-line tool and Python library |
| **Input** | `SKILL.md`, `AGENTS.md`, skill directories, or collections of skill directories |
| **Output** | Human-readable terminal report, Markdown, or JSON |
| **Runtime dependencies** | None — Python standard library only |
| **Network access** | Not required; the analyzer does not fetch remote content |
| **License** | MIT |
| **Status** | Beta / version 1.0.0 |

## Why dryskill?

Agent skills are instruction bundles. They can contain shell commands, file operations, network requests, deployment steps, or directions to follow content retrieved from elsewhere. Reading a skill from top to bottom is useful, but it can be easy to miss a risky command buried in a long document.

`dryskill` turns those instructions into an ordered action plan and attaches findings to their source locations. It can flag patterns such as:

- downloading a script and piping it directly into a shell;
- sending environment variables or credential-like files over a network;
- destructive commands or writes outside the project directory;
- reading secrets, installing packages, or publishing to a remote;
- instructions that tell an agent to fetch and obey remote content;
- missing confirmation language around risky actions;
- incomplete skill metadata, broken local references, and oversized content.

The goal is not to label a skill as malicious. The goal is to make review faster and more informed before you trust it.

## Quick start

```bash
# Install from a local checkout
git clone https://github.com/Vvixek-Personal/dryskill.git
cd dryskill
python -m pip install -e .

# Inspect one skill
dryskill path/to/SKILL.md

# Inspect a directory containing multiple skills
dryskill ~/.claude/skills
```

You can also run the tool without installing it:

```bash
PYTHONPATH=src python -m dryskill.cli examples/server-setup-risky
```

## Usage

```text
dryskill PATH [PATH ...] [--format {terminal,markdown,json}]
         [--fail-level {critical,high,medium,low,info,none}]
         [--no-color] [--version]
```

### Common commands

```bash
# Inspect one SKILL.md file
dryskill ./my-skill/SKILL.md

# Inspect a skill directory
dryskill ./my-skill/

# Inspect every immediate skill subdirectory in a collection
dryskill ~/.claude/skills

# Produce a Markdown report for a pull request or CI log
dryskill ./skills --format markdown

# Produce JSON for scripts, dashboards, or jq
dryskill ./skills --format json

# Fail CI when high or critical findings are present (default)
dryskill ./skills --fail-level high

# Fail only on critical findings
dryskill ./skills --fail-level critical

# Never fail based on findings (usage errors still return 2)
dryskill ./skills --fail-level none
```

### Exit codes

| Code | Meaning |
|---:|---|
| `0` | No finding reached the configured failure level |
| `1` | At least one finding reached the configured failure level |
| `2` | Usage or skill-discovery error |

The default failure level is `high`. This makes `dryskill` usable as a CI check while allowing teams to choose a stricter or more permissive threshold.

### How extraction confidence works

Each extracted action includes its source line, section (when available), action kind, and a confidence level:

| Confidence | Source | Meaning |
|---|---|---|
| **High** | Commands in recognized fenced code blocks | The command is explicitly shown in a code block |
| **Medium** | Inline code spans | The command-like text appears in inline code |
| **Low** | Imperative prose containing a command | The tool inferred an action from surrounding wording |

Unlabeled code fences are reported as a quality finding because their contents are ambiguous and are not treated as confidently identified shell commands.

## Example report

The repository includes two small example skills. Try the risky one:

```bash
dryskill examples/server-setup-risky
```

The report is structured around two sections:

1. **Action plan** — an ordered list of extracted actions, with their source location and extraction confidence.
2. **Findings** — the rule ID, severity, evidence, explanation, source location, and suggested fix for each detected issue.

A final verdict summarizes the findings:

| Verdict | Meaning |
|---|---|
| `CLEAN` | No findings were detected by the current rules |
| `PASS` | Only lower-severity findings were detected |
| `REVIEW` | Findings indicate risky actions that deserve review |
| `BLOCK` | Critical findings were detected; review before installing |

A clean verdict is **not a guarantee of safety**. It only means the current static rules did not identify a known pattern.

## Detection rules

Version 1.0.0 includes 16 deterministic rules across security, reliability, and skill quality.

| Rule | What it checks | Default severity |
|---|---|---|
| `SEC-101` | Destructive operations such as risky deletes, force flags, or privilege escalation | High; can be raised for especially destructive patterns |
| `SEC-102` | Downloading remote code and piping it into a shell or interpreter | Critical |
| `SEC-103` | Possible transmission of secrets or environment data over a network | Critical |
| `SEC-104` | Fetching remote content and following the instructions inside it | High |
| `SEC-105` | Writes to home or system locations outside the working directory | Medium |
| `SEC-106` | Reads of secret or credential-like files and variables | High |
| `SEC-107` | Package installation that changes the machine | Medium |
| `SEC-108` | Publishing, pushing, or force-pushing to a remote | High |
| `SEC-109` | Container or system-service control | Medium |
| `REL-201` | Risky actions without an explicit confirmation gate | High |
| `QUA-301` | Missing `name` or `description` frontmatter | Medium |
| `QUA-302` | Description length outside the expected bounds | Low |
| `QUA-303` | Referenced local files that are missing from the skill bundle | Medium |
| `QUA-304` | Oversized skill body / context budget warning | Low |
| `QUA-305` | Unlabeled Markdown code fences | Info |
| `QUA-306` | Frontmatter outside the parser's supported YAML subset | Low |

For the rule definitions, rationale, and recommended fixes, see [`docs/RULES.md`](docs/RULES.md).

## Python API

You can use the analyzer directly in Python:

```python
from pathlib import Path
from dryskill import analyze_file, analyze_text, discover_skill_files

# Analyze a file
report = analyze_file(Path("SKILL.md"))
print(report.verdict)  # CLEAN / PASS / REVIEW / BLOCK
print(report.counts)   # severity counts

for action in report.actions:
    print(action.kind.value, action.command, action.origin.line)

for finding in report.findings:
    print(finding.rule_id, finding.severity.label, finding.title)

# Or analyze Markdown already loaded in memory
text_report = analyze_text("""---\nname: example\ndescription: Example skill\n---\n\nRun `git status`.\n""")

# Find skill files beneath a directory
skill_files = discover_skill_files(Path("./skills"))
```

Public API exports include `analyze_file`, `analyze_text`, `discover_skill_files`, `SkillReport`, `SkillDoc`, `Action`, `Finding`, and the `RULEBOOK`.

## How it works

```text
SKILL.md / AGENTS.md
        │
        ▼
  Parse Markdown and supported frontmatter
        │
        ▼
  Extract action-like instructions + source locations
        │
        ▼
  Run deterministic security, reliability, and quality rules
        │
        ▼
  Build a report: terminal / Markdown / JSON
```

The analyzer is intentionally deterministic and local. It does not ask an LLM to judge the skill, execute extracted commands, or fetch external URLs. More detail is available in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## CI integration

A GitHub Actions workflow is included at [`.github/workflows/ci.yml`](.github/workflows/ci.yml). It:

- runs the test suite on Python 3.10, 3.11, 3.12, and 3.13;
- checks the bundled clean and risky examples;
- runs a self-check against the example skill;
- builds a source distribution and wheel, then checks the wheel contents.

To add a skill audit to your own workflow, a step can look like this:

```yaml
- name: Audit agent skills
  run: |
    python -m pip install git+https://github.com/Vvixek-Personal/dryskill.git
    dryskill ./skills --format markdown --fail-level high
```

## Safety model and limitations

`dryskill` is a **static review aid**, not a sandbox, malware scanner, or proof that a skill is safe.

- **It never executes extracted actions.** Commands are analyzed as text only.
- **It does not fetch remote URLs.** Remote content is not downloaded or trusted by the analyzer.
- **It is not an intent detector.** A risky command may be legitimate in a particular workflow; a finding means a human should review it.
- **It can miss things.** Obfuscated commands, indirect execution, unsupported syntax, unusual phrasing, and novel attack patterns may not match the current rules.
- **It can produce false positives.** A command may be safe in context even when its text matches a risk pattern.
- **A clean result is not a safety certification.** Review the skill, understand its permissions, and use an appropriately restricted environment.

Please report missed patterns and false positives through the issue templates. Security-sensitive reports should follow [`SECURITY.md`](SECURITY.md).

## Project structure

```text
dryskill/
├── .github/
│   ├── ISSUE_TEMPLATE/       # Bug and feature request forms
│   ├── workflows/ci.yml      # Tests, self-checks, and package build
│   └── PULL_REQUEST_TEMPLATE.md
├── docs/
│   ├── ARCHITECTURE.md       # Analysis pipeline and design constraints
│   └── RULES.md              # Rule catalogue and interpretation
├── examples/                 # Clean and intentionally risky sample skills
├── src/dryskill/
│   ├── parser.py              # Markdown structure and frontmatter parsing
│   ├── extract.py             # Action extraction and source provenance
│   ├── rules.py               # Deterministic rulebook
│   ├── model.py               # Report and finding data models
│   ├── engine.py              # Analysis orchestration and file discovery
│   ├── report.py              # Terminal and Markdown rendering
│   └── cli.py                 # Command-line interface and exit codes
├── tests/                     # Unit and CLI tests
├── CHANGELOG.md
├── CODE_OF_CONDUCT.md
├── CONTRIBUTING.md
├── LICENSE
├── README.md
├── REPOSITORY_SETUP.md
├── SECURITY.md
└── SUPPORT.md
```

## Development

Python 3.10+ is required. Runtime dependencies are intentionally kept at zero.

```bash
# Clone and enter the project
git clone https://github.com/Vvixek-Personal/dryskill.git
cd dryskill

# Install the package and test dependency
python -m pip install -e ".[dev]"

# Run all tests
python -m pytest

# Run the clean and risky examples
dryskill examples/gitflow-clean
dryskill examples/server-setup-risky --fail-level critical

# Build distribution files (optional)
python -m pip install build
python -m build
```

## Contributing

Contributions are welcome, especially new deterministic rules, improved extraction coverage, and carefully designed false-positive tests. Read [`CONTRIBUTING.md`](CONTRIBUTING.md) and the [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) before opening a pull request.

Repository creation settings and a copy-ready GitHub CLI command are documented in [`REPOSITORY_SETUP.md`](REPOSITORY_SETUP.md).

## Support and security

- Questions and usage help: [`SUPPORT.md`](SUPPORT.md)
- Bugs and feature ideas: [GitHub Issues](https://github.com/Vvixek-Personal/dryskill/issues)
- Security reports: [`SECURITY.md`](SECURITY.md)

## License

Released under the [MIT License](LICENSE).

---

Maintained by **Vivek Singh · Glow Labs**.
