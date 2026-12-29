---
name: git-flow-helper
description: Guides a safe git feature branch workflow - status, diff, tests, commit drafting, reviewable PR. Read-only until the user approves each write.
version: 1.0.0
license: MIT
---

# Git flow helper

## Check state

First, look at what changed:

```bash
git status --short
git diff --stat
git log --oneline -10
```

## Run tests

Run the test suite before proposing a commit:

```bash
python3 -m pytest -q
```

## Draft the commit

Write a conventional-commit message from the diff, then show it to the user.
Before creating any commit, confirm with the user that the message and the
staged files are right.

## Open a pull request

Only after the user approves, and never force-push:

```bash
gh pr create --fill
```
