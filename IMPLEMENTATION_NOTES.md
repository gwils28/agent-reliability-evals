# Implementation notes

What changed with respect to the study plan and `SPEC.md`, and why. Newest last.

## 2026-07-21: scaffolding
- Tooling: `uv` for the environment, `ruff` for lint/format, `pytest` for tests and the eval gate.
- The anthropic SDK 2.x no longer exposes `temperature` on `messages.create`, and the API rejects
  sampling parameters on current models. The plan's "temperature 0" requirement is replaced by:
  strict structured output, low effort, a versioned verdict cache, and a stability protocol that
  measures agreement across repeated live runs (see `judge.py`).

## 2026-07-23 to 2026-08-06: golden set, evaluators, harness
- **Positives vs traps.** With 4 traps in 15 cases, a faithfulness rate over the whole set caps at
  11/15 = 0.73, so the 0.85 gate of the plan could never pass and "degrading an answer makes the run
  fail" would be meaningless. Decision: `faithfulness_rate` is measured on the 11 positives; the
  traps are evaluator probes and must all be caught (`trap_detection_rate == 1`, else exit 2).
- **Guardrail and judge run independently.** The first harness skipped the judge when the citation
  guardrail failed. Faithful but uncited answers (g10, g11) then counted as unfaithful and the
  baseline fell to 0.818. Both evaluators now always run; a case passes only if both pass.
- **Seed verdicts.** No Anthropic credentials were available while building the repository. The
  21 cached verdicts are hand-written `seed` records (`model: seed-manual`), flagged as such in the
  cache, its README and the docs. A live run supersedes them.
- **Exit codes.** 0 pass, 1 below threshold, 2 invalid evaluator, 3 judge unavailable: agent
  failures, evaluator failures and infrastructure failures stay distinguishable.

## 2026-08-17 to 2026-08-25: site and chapters
- Figures are rendered at build time from the package, never committed.
- The AWS article "Evaluating Deep Agents using LangSmith on AWS" could not be read (the page
  returned navigation only, twice). The docs say so instead of summarising it from memory.
- Reported numbers from Khanal et al. (2026) are quoted as published. Two internal inconsistencies
  of the paper (VAF definition, step limit) are pointed out in the chapter.
