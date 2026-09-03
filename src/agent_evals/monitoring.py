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

from dataclasses import dataclass, field

import numpy as np

from agent_evals.metrics import wilson_interval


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


# --- signals ------------------------------------------------------------------------


def population_stability_index(expected: np.ndarray, actual: np.ndarray, bins: int = 10) -> float:
    """PSI between two score samples, bins from the expected (calibration) quantiles.

    Rule of thumb: < 0.1 stable, 0.1-0.25 moderate shift, > 0.25 major shift.
    """
    edges = np.quantile(expected, np.linspace(0, 1, bins + 1))
    edges[0], edges[-1] = -np.inf, np.inf
    e = np.histogram(expected, edges)[0] / len(expected)
    a = np.histogram(actual, edges)[0] / len(actual)
    e, a = np.clip(e, 1e-6, None), np.clip(a, 1e-6, None)
    return float(np.sum((a - e) * np.log(a / e)))


def centroid_drift(calibration: np.ndarray, current: np.ndarray) -> float:
    """Euclidean distance between centroids, in units of the calibration spread."""
    spread = np.sqrt(np.mean(np.sum((calibration - calibration.mean(0)) ** 2, axis=1)))
    return float(np.linalg.norm(current.mean(0) - calibration.mean(0)) / spread)


def out_of_distribution_rate(
    calibration: np.ndarray, current: np.ndarray, quantile: float = 0.99, k: int = 512
) -> float:
    """Share of current queries farther from the calibration set than its own 99th percentile.

    Distance = distance to the nearest of ``k`` reference calibration points (a cheap kNN
    proxy). The cut-off is the ``quantile`` of that distance for held-out calibration points,
    disjoint from the reference ones.
    """
    rng = np.random.default_rng(0)
    idx = rng.permutation(len(calibration))
    ref = calibration[idx[:k]]
    held_out = calibration[idx[k : k + 2000]]

    def nearest(x: np.ndarray) -> np.ndarray:
        return np.sqrt(((x[:, None, :] - ref[None, :, :]) ** 2).sum(-1)).min(axis=1)

    cut = np.quantile(nearest(held_out), quantile)
    return float(np.mean(nearest(current) > cut))


@dataclass
class DailySignals:
    day: list[int] = field(default_factory=list)
    n_sampled: list[int] = field(default_factory=list)
    faithfulness: list[float] = field(default_factory=list)
    relevance: list[float] = field(default_factory=list)
    no_doc_rate: list[float] = field(default_factory=list)
    reranker_psi: list[float] = field(default_factory=list)
    input_drift: list[float] = field(default_factory=list)
    ood_rate: list[float] = field(default_factory=list)
    guardrail_rate: list[float] = field(default_factory=list)
    escalation_rate: list[float] = field(default_factory=list)
    disagreements: list[int] = field(default_factory=list)
    new_topic_share: list[float] = field(default_factory=list)  # simulation truth, not observable


def compute_signals(days: list[DayTraffic], cfg: TrafficConfig | None = None) -> DailySignals:
    """Daily reference-free signals, against a calibration window of the first days."""
    cfg = cfg or TrafficConfig()
    calib = days[: cfg.calibration_days]
    calib_emb = np.concatenate([d.embeddings for d in calib])
    calib_scores = np.concatenate([d.reranker_top for d in calib])
    s = DailySignals()
    for d in days:
        smp = d.sampled
        s.day.append(d.day)
        s.n_sampled.append(int(smp.sum()))
        s.faithfulness.append(float(d.faithful[smp].mean()))
        s.relevance.append(float(d.relevant[smp].mean()))
        s.no_doc_rate.append(float(np.mean(d.reranker_top < cfg.relevance_threshold)))
        s.reranker_psi.append(population_stability_index(calib_scores, d.reranker_top))
        s.input_drift.append(centroid_drift(calib_emb, d.embeddings))
        s.ood_rate.append(out_of_distribution_rate(calib_emb, d.embeddings[:400]))
        s.guardrail_rate.append(float(d.guardrail_triggered.mean()))
        s.escalation_rate.append(float(d.escalated.mean()))
        # Judge says unfaithful but the answer is cited, or the reverse: worth a human look.
        s.disagreements.append(int(np.sum(smp & (d.faithful != d.cited))))
        s.new_topic_share.append(float(d.new_topic.mean()))
    return s


# --- alerting -------------------------------------------------------------------------


@dataclass(frozen=True)
class RollingFaithfulness:
    day: list[int]
    rate: list[float]
    low: list[float]
    high: list[float]


def rolling_faithfulness(days: list[DayTraffic], window: int = 7) -> RollingFaithfulness:
    """Faithfulness over a sliding window of sampled traces, with a 95% Wilson interval."""
    out = RollingFaithfulness([], [], [], [])
    for i in range(len(days)):
        chunk = days[max(0, i - window + 1) : i + 1]
        k = int(sum(d.faithful[d.sampled].sum() for d in chunk))
        n = int(sum(d.sampled.sum() for d in chunk))
        lo, hi = wilson_interval(k, n)
        out.day.append(days[i].day)
        out.rate.append(k / n)
        out.low.append(lo)
        out.high.append(hi)
    return out


@dataclass(frozen=True)
class Alert:
    day: int
    signal: str
    level: str  # "warning" | "critical"
    value: float


def detect_alerts(
    signals: DailySignals,
    rolling: RollingFaithfulness,
    threshold: float = 0.85,
    psi_warning: float = 0.1,
    psi_critical: float = 0.25,
    ood_warning: float = 0.05,
    guardrail_warning: float = 0.06,
) -> list[Alert]:
    """First alert per signal and level.

    Faithfulness: *warning* when the rolling estimate falls under the threshold,
    *critical* when even the upper bound of its interval does (statistically below).
    """
    rules = {
        ("faithfulness", "warning"): lambda i: rolling.rate[i] < threshold,
        ("faithfulness", "critical"): lambda i: rolling.high[i] < threshold,
        ("reranker_psi", "warning"): lambda i: signals.reranker_psi[i] > psi_warning,
        ("reranker_psi", "critical"): lambda i: signals.reranker_psi[i] > psi_critical,
        ("ood_rate", "warning"): lambda i: signals.ood_rate[i] > ood_warning,
        ("guardrail_rate", "warning"): lambda i: signals.guardrail_rate[i] > guardrail_warning,
    }
    values = {
        "faithfulness": rolling.rate,
        "reranker_psi": signals.reranker_psi,
        "ood_rate": signals.ood_rate,
        "guardrail_rate": signals.guardrail_rate,
    }
    alerts = []
    for (name, level), rule in rules.items():
        for i in range(len(signals.day)):
            if rule(i):
                alerts.append(Alert(signals.day[i], name, level, values[name][i]))
                break
    return sorted(alerts, key=lambda a: (a.day, a.signal))


# --- human loop and trace-to-eval -------------------------------------------------------


@dataclass(frozen=True)
class QueueItem:
    day: int
    index: int
    priority: int  # 0 = highest
    reason: str


def annotation_queue(
    days: list[DayTraffic], relevance_threshold: float = 0.5, capacity_per_day: int = 20
) -> list[QueueItem]:
    """Sampled traces worth a human look, highest priority first, capped per day.

    Priority 0: the judge says unfaithful while the answer is cited (a confident-looking
    hallucination, or a judge error: either way a human must decide).
    Priority 1: the judge says faithful but nothing is cited.
    Priority 2: the judge says unfaithful and retrieval was weak (likely a coverage gap).
    """
    queue: list[QueueItem] = []
    for d in days:
        items = []
        for i in np.flatnonzero(d.sampled):
            if not d.faithful[i] and d.cited[i]:
                items.append(QueueItem(d.day, int(i), 0, "judge=0, cited"))
            elif d.faithful[i] and not d.cited[i]:
                items.append(QueueItem(d.day, int(i), 1, "judge=1, uncited"))
            elif not d.faithful[i] and d.reranker_top[i] < relevance_threshold:
                items.append(QueueItem(d.day, int(i), 2, "judge=0, weak retrieval"))
        queue.extend(sorted(items, key=lambda q: q.priority)[:capacity_per_day])
    return queue


def trace_to_golden_candidate(trace: dict, case_id: str) -> dict:
    """Turn a production trace into a golden-set candidate awaiting a human label.

    ``trace`` holds ``question``, ``passages`` (list of texts, in retrieval order),
    ``answer`` and, optionally, the online ``judge_score`` and ``judge_reasoning``.
    The label and category stay empty on purpose: the online judge's opinion is kept in
    ``notes`` as a hint, never promoted to ground truth.
    """
    return {
        "id": case_id,
        "question": trace["question"],
        "context": [{"id": f"P{i + 1}", "text": t} for i, t in enumerate(trace["passages"])],
        "answer": trace["answer"],
        "label_grounded": None,
        "category": None,
        "notes": (
            f"from production; online judge={trace.get('judge_score')}: "
            f"{trace.get('judge_reasoning', '')}"
        ).strip(),
    }


# --- sampling trade-off ------------------------------------------------------------------


def detection_lag(
    sample_rate: float,
    seeds: range = range(10),
    threshold: float = 0.85,
    window: int = 7,
    base: TrafficConfig | None = None,
) -> dict[str, float]:
    """Mean days from the topic shift to the first faithfulness warning and critical alert.

    A run that never raises the alert counts as the full remaining horizon (a lower bound
    on the true lag). Also returns the share of runs with a false warning before the shift.
    """
    base = base or TrafficConfig()
    lags = {"warning": [], "critical": [], "false_warning": []}
    for seed in seeds:
        cfg = TrafficConfig(**{**base.__dict__, "sample_rate": sample_rate, "seed": seed})
        rolling = rolling_faithfulness(simulate_traffic(cfg), window=window)
        horizon = cfg.days - cfg.shift_day
        after = range(cfg.shift_day, cfg.days)
        warn = next((d for d in after if rolling.rate[d] < threshold), None)
        crit = next((d for d in after if rolling.high[d] < threshold), None)
        lags["warning"].append(horizon if warn is None else warn - cfg.shift_day)
        lags["critical"].append(horizon if crit is None else crit - cfg.shift_day)
        early = range(window, cfg.shift_day)
        lags["false_warning"].append(any(rolling.rate[d] < threshold for d in early))
    return {k: float(np.mean(v)) for k, v in lags.items()}
