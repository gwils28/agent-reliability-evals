# Implementation notes

What changed with respect to the study plan and `SPEC.md`, and why. Newest last.

## 2026-07-21: scaffolding
- Tooling: `uv` for the environment, `ruff` for lint/format, `pytest` for tests and the eval gate.
- The anthropic SDK 2.x no longer exposes `temperature` on `messages.create`, and the API rejects
  sampling parameters on current models. The plan's "temperature 0" requirement is replaced by:
  strict structured output, low effort, a versioned verdict cache, and a stability protocol that
  measures agreement across repeated live runs (see `judge.py`).
