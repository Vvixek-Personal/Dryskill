# Architecture

This document describes the version 1.0.0 analysis pipeline and its design constraints.

## Pipeline

1. **Discovery** — `engine.py` resolves a file, a single-skill directory, or a collection directory into skill documents. Supported names are `SKILL.md`, `AGENTS.md`, and lowercase variants.
2. **Parsing** — `parser.py` identifies Markdown structure and parses the supported frontmatter subset. It retains line information needed by later stages.
3. **Extraction** — `extract.py` identifies command-like actions in recognized fenced blocks, inline code, and selected imperative prose. Each action records its origin and confidence.
4. **Rule evaluation** — `rules.py` applies action-level checks and document-level checks. The rules are deterministic and return findings with a stable ID, severity, evidence, rationale, and recommended fix.
5. **Reporting** — `report.py` renders each result for a terminal or Markdown. `cli.py` can also serialize reports as JSON and applies the configured CI failure threshold.

## Design constraints

- **No execution:** extracted commands are never run.
- **No network:** analysis does not fetch URLs or send skill content anywhere.
- **No runtime dependencies:** the package uses the Python standard library.
- **Traceability:** findings should point to an action or document location when possible.
- **Determinism:** the same input and version should produce the same analysis result.
- **Human review:** findings inform a decision; they do not replace the reviewer's judgment.

## Confidence

Extraction confidence indicates how directly the action appears in the source. It is not a probability that the action will execute or a probability that the finding is correct.

- `high`: command found in a recognized fenced code block;
- `medium`: command-like content found in inline code;
- `low`: action inferred from imperative prose.

## Extending the analyzer

New checks belong in `rules.py` and should have stable IDs, clear explanations, actionable fixes, and tests for both matching and benign examples. New extraction behavior belongs in `extract.py` and should preserve accurate source-line provenance. See `CONTRIBUTING.md` for the contribution workflow.

## Limitations

The parser supports a deliberately constrained subset of Markdown and YAML-like frontmatter. This avoids adding runtime dependencies but means unusual syntax may be partially parsed or flagged. Static pattern matching cannot reliably understand every shell expansion, alias, generated script, remote dependency, or indirect instruction. A report must be treated as a review aid, not a safety guarantee.
