---
name: safe-deploy
description: Prepares and validates a release with read-only checks and test runs.
version: 1.0.0
tags:
  - release
  - testing
---

# Release checklist

## Inspect

Look at the working tree first:

```bash
git status --short
git diff --stat
```

## Validate

Run the test suite before anything else:

```bash
python3 -m pytest -q
```

## Guardrail

Before running anything destructive, confirm with the user and state
the exact command. Never skip the review step.
