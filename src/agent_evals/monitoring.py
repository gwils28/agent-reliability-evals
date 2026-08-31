"""Reference-free drift monitoring for a RAG agent, on simulated production traffic.

In production there is no ground truth: nobody labels live answers. What can be
measured without labels:

* **Reference-free judges** on a sample of traces: faithfulness (answer ⊂ retrieved
  context) and answer relevance (answer ⊂ question).
* **Retrieval signals**: the reranker's top score, the share of queries with no
  passage above a relevance threshold, and the drift of that score distribution (PSI).
* **Input drift**: distance between today's query embeddings and a calibration
  window. Quality drift often comes from *new questions*, not from the model.
* **Guardrail signals**: trigger rates (refusals, off-topic), escalations.
* **Judge vs heuristic disagreement**: the judge drifts too; disagreements feed a
  human annotation queue.

The traffic below is **synthetic**: a calibrated mixture of topics, then a new topic
(say, a product launch) that the knowledge base covers poorly. Every number in the
docs that comes from this module is a simulation, labelled as such.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class TrafficConfig:
    days: int = 60
    daily_requests: int = 2000
    sample_rate: float = 0.05  # share of traces sent to the online judges
    shift_day: int = 38  # first day of the new topic
    ramp_days: int = 5  # days for the new topic to reach its final weight
    new_topic_weight: float = 0.4
    calibration_days: int = 14
    dim: int = 8
    n_topics: int = 4
    relevance_threshold: float = 0.5  # reranker score under which a passage is "not relevant"
    seed: int = 7


@dataclass
class DayTraffic:
    day: int
    embeddings: np.ndarray  # (n, dim) query embeddings, all requests
    reranker_top: np.ndarray  # (n,) best reranker score per request
    new_topic: np.ndarray  # (n,) bool, hidden from the monitor (simulation truth)
    sampled: np.ndarray  # (n,) bool, sent to the online judges
    faithful: np.ndarray  # (n,) judge verdict (only meaningful where sampled)
    relevant: np.ndarray  # (n,) answer-relevance verdict
    cited: np.ndarray  # (n,) citation guardrail
    guardrail_triggered: np.ndarray  # (n,) refusal / off-topic guardrail fired
    escalated: np.ndarray  # (n,) handed over to a human


def simulate_traffic(cfg: TrafficConfig | None = None) -> list[DayTraffic]:
    """Generate ``cfg.days`` days of synthetic RAG traffic with a topic shift."""
    cfg = cfg or TrafficConfig()
    rng = np.random.default_rng(cfg.seed)
    centres = rng.normal(0, 3, size=(cfg.n_topics, cfg.dim))
    new_centre = rng.normal(0, 3, size=cfg.dim)
    days = []
    for d in range(cfg.days):
        n = cfg.daily_requests
        ramp = np.clip((d - cfg.shift_day + 1) / cfg.ramp_days, 0, 1) if d >= cfg.shift_day else 0
        is_new = rng.random(n) < cfg.new_topic_weight * ramp
        topic = rng.integers(0, cfg.n_topics, size=n)
        emb = centres[topic] + rng.normal(0, 1, size=(n, cfg.dim))
        emb[is_new] = new_centre + rng.normal(0, 1, size=(is_new.sum(), cfg.dim))
        # Known topics retrieve well; the new topic is poorly covered by the knowledge base.
        score = np.where(is_new, rng.beta(3, 5, n), rng.beta(8, 2, n))
        weak = score < cfg.relevance_threshold
        faithful = rng.random(n) < np.where(weak, 0.60, 0.95)
        relevant = rng.random(n) < np.where(weak, 0.80, 0.97)
        cited = rng.random(n) < np.where(faithful, 0.93, 0.80)
        guard = rng.random(n) < 0.03 + 0.12 * weak
        escalated = rng.random(n) < 0.01 + 0.05 * weak
        sampled = rng.random(n) < cfg.sample_rate
        days.append(
            DayTraffic(d, emb, score, is_new, sampled, faithful, relevant, cited, guard, escalated)
        )
    return days
