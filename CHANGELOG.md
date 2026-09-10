# Changelog

## 0.1.0 (2026-09-10)

First complete version.

- Golden set of 15 labelled RAG cases (11 positives, 4 traps, 6 degraded answers).
- Deterministic citation guardrail and binary LLM-as-judge with a versioned verdict cache
  (replay, live and auto modes).
- Offline harness with `faithfulness_rate`, `citation_pass_rate`, `trap_detection_rate` and exit
  codes 0/1/2/3; the same gate as a pytest test in CI.
- Judge reliability: confusion matrix, Cohen's kappa, Wilson intervals, 3-run stability protocol.
- Reliability metrics: `pass@k`, `pass^k`, RDC, VAF, GDS, meltdown onset.
- Reference-free drift monitoring on simulated traffic: input drift, reranker PSI, rolling
  faithfulness with alerts, annotation queue, trace-to-eval candidates.
- Bilingual Quarto site (FR/EN) with 10 pages per language, parity check and GitHub Pages
  deployment.
