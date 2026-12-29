# Contributing to dryskill

Thanks for helping make skills safer to install. The best contributions, in
order of value:

## 1. New rules (the project's growth path)

Every rule lives in `src/dryskill/rules.py` as one entry in `RULEBOOK` (id,
title, severity, why, fix) plus either an action predicate or a document
check. A good rule:

- **is deterministic** — a regex/set membership you can reason about, not a
  vibe. No LLM in the analyzer.
- **carries a real `why` and `fix`** — a finding should teach the reader.
- **avoids false positives** — test that a benign command does *not* trigger it.
- keeps IDs stable: `SEC-` security, `REL-` reliability, `QUA-` quality.

Add your rule to the table in the README and a test with both a trigger and a
non-trigger fixture line.

## 2. Better extraction

Extraction gaps matter more than new rules. If a pattern of skill writing
produces commands the plan doesn't show (new fence style, new imperative
phrasing), that's a high-value fix — see `src/dryskill/extract.py`.

## 3. Fixtures and corpus

Small, synthetic, clearly-licensed example skills that demonstrate a rule are
worth a lot. Real-world snippets must be anonymized/paraphrased.

## Workflow

```bash
pip install -e .
python -m pytest        # everything must pass; keep it fast (<1s) and offline
```

Style: stdlib only (zero runtime dependencies is a product feature), Python
3.10+, lines ≲110 cols. Don't add a dependency to avoid a little code.

## Reporting a vulnerability

See [SECURITY.md](SECURITY.md).
