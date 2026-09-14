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
  cache, its README and the docs. A live run supersedes them (done on 2026-09-14, see below).
- **Exit codes.** 0 pass, 1 below threshold, 2 invalid evaluator, 3 judge unavailable: agent
  failures, evaluator failures and infrastructure failures stay distinguishable.

## 2026-08-17 to 2026-08-25: site and chapters
- Figures are rendered at build time from the package, never committed.
- The AWS article "Evaluating Deep Agents using LangSmith on AWS" could not be read (the page
  returned navigation only, twice). The docs say so instead of summarising it from memory.
- Reported numbers from Khanal et al. (2026) are quoted as published. Two internal inconsistencies
  of the paper (VAF definition, step limit) are pointed out in the chapter.

## 2026-08-27 to 2026-09-10: judge reliability, monitoring, polish
- **Stability is measured, not configured.** `agent-evals stability --runs 3` judges the 21 items
  three times without the cache; exit 0 only if every item gets identical verdicts. First run on
  2026-09-14 (see below); the docs plot `reports/stability.json`.
- **Why a noisy judge matters.** `metrics.gate_flip_probability` shows that, with 10/11 truly
  faithful answers, a judge flipping 5% of verdicts makes two gate runs disagree about 47% of the
  time. This motivates replaying frozen verdicts in CI.
- **Sample size.** A perfect 11/11 only proves faithfulness above 0.74 (Wilson, 95%). The gate is
  documented as a regression detector, not a statistical proof of quality.
- **Monitoring is a simulation.** `monitoring.py` generates synthetic traffic with a topic shift on
  day 38. Upstream signals (out-of-distribution inputs, reranker PSI) fire within 0 to 2 days;
  rolling faithfulness warns at +6 days and becomes statistically significant at +16 days.
  Increasing the judge sampling rate does not move the warning (bounded by the 7-day window and
  the ramp of the drift); it brings the critical alert forward.
- **Unverified market figures** quoted in the study plan (agent failure rates, funding rounds,
  lab-to-production gap) are left out of the docs.
- **French typography** in figures and tables: decimal comma and `5 %` through `i18n.num` and
  `i18n.pct`.
- **Notebook.** The harness chapter is also rendered as `harness-lab.ipynb`; the setup cell is
  visible (folded) so the notebook runs on its own.

## 2026-09-14: live judge verdicts
- Credentials became available. `run --mode live` and `run --degrade 6 --mode live` with
  `claude-opus-5-5`: the judge agrees with the human label on all 21 items (11 positives grounded,
  4 traps caught, 6 degraded answers rejected), hence also with every seed verdict. Baseline gate
  PASS at 1.000; with 6 degraded answers FAIL at 0.455 (exit 1).
- `stability --runs 3`: 63 calls, `consistency_rate` 1.000, no unstable item.
- The key lives in a git-ignored `.env` read with `uv run --env-file .env`, so it stays scoped to
  this project; Claude Code is denied reading it (`.claude/settings.json`).
- Model prose contained em dashes, which the repository bans. `judge.normalise_text` replaces them
  with a hyphen before storage, and a test checks the committed cache.
- Caveat: 21 items is a small sample (perfect 11/11 only bounds faithfulness above 0.74, Wilson
  95%), and agreement with labels written by the repository author is not an independent audit.
