# SPEC: agent-reliability-evals

Output of the scoping interview (2026-07-21). This file is the contract the
implementation is checked against. Deviations go to `IMPLEMENTATION_NOTES.md`.

## Goal

Show, with runnable code and an exhaustive bilingual documentation site, how to
make an LLM agent *provably* reliable before and after it ships:

1. **Offline**: an eval harness for a RAG agent that gates a quality threshold
   exactly like a unit test (non-zero exit code below the threshold).
2. **Online**: a reference-free monitoring design that detects quality drift
   in production without ground-truth labels.
3. **Concepts**: reliability science (pass^k, decay with horizon), eval
   practices (binary rubrics, grade the outcome not the path), and the
   taxonomy of agent evaluation.

## Decisions taken during the interview

| Topic | Decision |
|---|---|
| Judge provider | Anthropic API (`anthropic` SDK), model configurable, default `claude-opus-5-5`. |
| Offline reproducibility | Versioned JSONL cache of verdicts. Without credentials the harness replays the cache, so CI and the docs build need no API key. A live run (`--mode live`) refreshes it. |
| Language | Full FR/EN bilingualism: sources in `src/fr/` and `src/en/`, outputs in `fr/` and `en/`, labels through `set_lang("fr"|"en")`, `GLOSSARY.md`, parity check in the build. Code, docstrings, logs and tests are in English. |
| Repository | `gwils28/agent-reliability-evals`, public, site on GitHub Pages. |
| Workflow | Issues, feature branches, pull requests, `--no-ff` merges. |

## Functional requirements

### Golden set
- 12 to 15 cases: `{id, question, context (passages P1..Pn), answer, label_grounded in {0,1}, category}`.
- 3 to 4 traps: plausible answers that are **not** supported by the context.
- Each case may carry a `degraded_answer` used to simulate a quality drop.

### Evaluators
- `judge_groundedness(question, context, answer) -> (0|1, reasoning)`:
  LLM-as-judge, strict binary rubric ("is the answer fully supported by the
  context? yes/no"), structured JSON output, reasoning kept for audit.
- `guardrail_has_citation(answer, context) -> bool`: deterministic, zero LLM
  call; true when the answer anchors at least one passage of the context.

### Harness
- `run_eval(golden, threshold=0.85)`: computes `faithfulness_rate` and
  `citation_pass_rate`, prints failed cases, exits with code 1 when
  `faithfulness_rate < threshold`.
- A pytest test gates the same threshold.
- Success criterion: runs on the 15 cases, reports aggregate and per-case
  results, detects the traps, and fails (exit code != 0) when answer quality is
  artificially lowered. Bonus: idempotent judge (same cases, same score on 3 runs).

### Monitoring (simulation)
- Reference-free signals on sampled traffic (faithfulness, answer relevance),
  retrieval signals (reranker score, no-doc rate), input embedding drift,
  guardrail trigger rates, judge/heuristic disagreement queue, rolling alerts,
  failed traces fed back as offline eval cases.

## Documentation requirements

- Quarto site, one chapter per block of the study plan, each with diagrams
  (Mermaid) and figures generated from the code.
- Every chart title and legend goes through the label dictionary.
- Claims about external sources must come from the sources themselves; anything
  that could not be read is said so.

## Out of scope

- A real deployed RAG agent (answers are part of the golden set).
- Paid observability platforms (LangSmith, Patronus): mentioned, not required.
