# Changelog

All notable changes to dryskill are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] — 2026-12-29

### Added
- **Action plan extraction** — the core idea: every shell fence, session-style
  fence, inline code span, and quoted prose imperative in a skill becomes a
  numbered action with line/section provenance and a confidence level.
- 16 rules: `SEC-101…109` (destructive ops, RCE pipes, secret exfiltration —
  including whole-environment dumps piped to the network — instruction-relay
  injection, writes outside cwd, secret reads, package installs, remote
  publishing, container/system control), `REL-201` (missing confirmation gate),
  and `QUA-301…306` (frontmatter metadata, description bounds, broken file
  references, oversized bodies, unlabeled fences, unparseable frontmatter).
- CLI with terminal (color), Markdown, and JSON output; CI-friendly exit codes
  (`--fail-level`); multi-skill summaries for auditing a whole skills
  directory.
- Dependency-free frontmatter parser (YAML subset), so the analyzer itself has
  zero dependencies and never touches the network.
- 54 tests, including four fixture skills (safe / malicious / sloppy /
  unmarked) and CLI end-to-end tests.
- GitHub Actions CI matrix (Python 3.10–3.13).
