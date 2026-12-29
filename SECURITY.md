# Security Policy

dryskill is a static analyzer: it reads skill files and never executes, or
network-fetches, anything. Keep it that way — new code must not add network
calls, subprocesses, or eval-shaped behavior.

## Reporting a vulnerability

Use GitHub's private vulnerability reporting on this repository, or open an
issue marked **security**. Please include:

- the exact skill text (or a minimal reproduction) that dryskill mishandles,
- what a careful human reviewer would conclude vs. what dryskill reports.

Two failure modes matter most:

1. **Miss** — a skill that should be BLOCK/REVIEW but reports CLEAN.
2. **Tool compromise** — any way dryskill itself executes code, exfiltrates,
   or trusts input beyond parsing it.

## Scope

In scope: the analyzer, CLI, and fixtures in this repo. Out of scope: third
party skills you analyze with it, and the behavior of agent platforms.
