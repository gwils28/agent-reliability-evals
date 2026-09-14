# agent-reliability-evals

*[Version française](README.fr.md)*

[![CI](https://github.com/gwils28/agent-reliability-evals/actions/workflows/ci.yml/badge.svg)](https://github.com/gwils28/agent-reliability-evals/actions/workflows/ci.yml)
[![Docs](https://github.com/gwils28/agent-reliability-evals/actions/workflows/docs.yml/badge.svg)](https://gwils28.github.io/agent-reliability-evals/)

How to make an LLM agent **provably** reliable: an offline eval harness that gates a release like a
unit test, an auditable LLM-as-judge, a deterministic guardrail, and reference-free drift monitoring
for production. Everything is documented in a bilingual site with figures recomputed from the code.

**Documentation: <https://gwils28.github.io/agent-reliability-evals/>**

## What is inside

| Part | What it does | Code |
|---|---|---|
| Golden set | 15 labelled RAG cases: 11 positives, 4 traps (plausible but unsupported answers), 6 degraded answers | `data/golden/`, `golden.py` |
| Citation guardrail | Deterministic: does the answer anchor at least one context passage? 0 LLM call | `guardrails.py` |
| LLM judge | Binary groundedness rubric, structured output, reasoning kept for audit, versioned cache | `judge_prompt.py`, `judge.py`, `cache.py` |
| Harness and gate | `faithfulness_rate`, `citation_pass_rate`, `trap_detection_rate`; non-zero exit below 0.85 | `harness.py`, `cli.py`, `tests/test_eval_gate.py` |
| Judge reliability | Confusion matrix, Cohen's kappa, Wilson intervals, 3-run stability protocol | `metrics.py`, `stability.py` |
| Reliability science | `pass@k`, `pass^k`, RDC, VAF, GDS, meltdown onset (Khanal et al., 2026) | `reliability.py` |
| Drift monitoring | Simulated production traffic, input drift, reranker PSI, rolling faithfulness, alerts, annotation queue, trace-to-eval | `monitoring.py` |

## Quickstart

```bash
make install          # uv sync
make eval             # harness on the golden set            -> exit 0
make eval-degraded    # 4 answers degraded                    -> exit 1
make test             # unit tests + the eval gate as a test
make docs             # bilingual Quarto site into _site/
```

```text
faithfulness_rate   1.000  (gate >= 0.85)
citation_pass_rate  0.867  (all cases)
trap_detection_rate 1.000  (traps, must be 1.000)

GATE: PASS faithfulness_rate 1.000 >= 0.85
```

Exit codes: `0` pass, `1` faithfulness below threshold (the agent regressed), `2` a trap was judged
grounded (the evaluator is invalid), `3` the judge could not run.

## Running the judge live

The judge calls the Anthropic API (`claude-opus-5-5` by default, `AGENT_EVALS_JUDGE_MODEL` to change
it). Current Claude models accept no `temperature`, so reproducibility comes from structured output,
the versioned verdict cache, and a stability protocol that measures agreement across runs.

```bash
# put ANTHROPIC_API_KEY=... in .env (git-ignored), or: ant auth login
uv run --env-file .env agent-evals run --mode live                 # re-judge every case, refresh the cache
uv run --env-file .env agent-evals run --degrade 6 --mode live  # same for the degraded answers
uv run --env-file .env agent-evals stability --runs 3  # 63 live calls, writes reports/stability.json
```

> **Provenance of the committed verdicts.** The 21 verdicts in `data/judge_cache/` were produced by
> `claude-opus-5-5` (`source: api`) on 2026-09-14. They agree with the human labels on every item,
> and the 3-run stability protocol found no unstable item (`reports/stability.json`). The 21 earlier
> hand-written `seed` records stay in the file for history; the last record for a key wins.

## Repository layout

```text
src/agent_evals/     package (code, docstrings and tests in English)
data/golden/         golden set (JSONL)
data/judge_cache/    versioned judge verdicts
tests/               unit tests and the eval gate
src/fr/, src/en/     documentation sources (Quarto), same file names in both languages
src/shared/          assets copied into each language project at build time
scripts/             parity check between the FR and EN docs
GLOSSARY.md          FR/EN terminology
SPEC.md              scoping contract; IMPLEMENTATION_NOTES.md: deviations and decisions
```

## License

MIT, see [LICENSE](LICENSE).
