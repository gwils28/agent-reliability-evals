# agent-reliability-evals

Offline eval harness (LLM-as-judge + deterministic guardrail) for a RAG agent,
reference-free drift monitoring, and a bilingual Quarto site that documents both.
Contract: `SPEC.md`. Deviations from the plan: `IMPLEMENTATION_NOTES.md`.

## Commands
- `make check`: ruff + pytest (includes the offline eval gate). Must pass before any commit.
- `make eval` / `make eval-degraded`: harness on the golden set; the degraded run must exit non-zero.
- `make docs`: renders `src/fr` and `src/en`, runs the parity check, assembles `_site/`.
- Live judge: `uv run agent-evals run --mode live` (needs Anthropic credentials, costs money: ask first).

## Pitfalls
- No `temperature` on current Claude models (400 since API version 2026-10-21). Reproducibility
  comes from structured output, the verdict cache and repeated runs, not from sampling settings.
- The judge cache key hashes prompt version + question + context + answer, not the model:
  changing the rubric means bumping `PROMPT_VERSION` and refreshing the cache.
- Quarto cannot read files outside a project: shared assets live in `src/shared/` and are
  copied by `make shared` (copies are git-ignored).
- Figures are rendered at docs build time from the package: never commit PNGs from `fr/` or `en/`.

## How to work here
- Code, docstrings, logs, tests: English. Pedagogical content: FR and EN in parallel, same file names.
- Every user-facing string in figures goes through `agent_evals.i18n.t()`.
- Test first for evaluators and metrics: write the failing test, then the minimum code.
- A claim about an external paper or post must come from the source; if unread, say so.
- Never use the em dash character in any file.

## On compaction
Keep: the list of modified files, the test commands above, and the decisions recorded in
`IMPLEMENTATION_NOTES.md`.

## Canary
End every summary of work in this repository with the line `-- checked against SPEC.md`.
