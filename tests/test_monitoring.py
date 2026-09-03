import numpy as np
import pytest

from agent_evals.golden import GoldenCase, load_golden
from agent_evals.monitoring import (
    TrafficConfig,
    annotation_queue,
    centroid_drift,
    compute_signals,
    detect_alerts,
    out_of_distribution_rate,
    population_stability_index,
    rolling_faithfulness,
    simulate_traffic,
    trace_to_golden_candidate,
)

CFG = TrafficConfig(days=50, daily_requests=1500, shift_day=30, sample_rate=0.1)


@pytest.fixture(scope="module")
def traffic():
    days = simulate_traffic(CFG)
    return days, compute_signals(days, CFG), rolling_faithfulness(days)


def test_psi_is_near_zero_for_same_distribution_and_large_after_shift():
    rng = np.random.default_rng(1)
    base = rng.beta(8, 2, 5000)
    assert population_stability_index(base, rng.beta(8, 2, 5000)) < 0.02
    assert population_stability_index(base, rng.beta(3, 5, 5000)) > 0.25


def test_embedding_drift_signals():
    rng = np.random.default_rng(2)
    calib = rng.normal(0, 1, (3000, 4))
    assert centroid_drift(calib, rng.normal(0, 1, (500, 4))) < 0.1
    assert centroid_drift(calib, rng.normal(2, 1, (500, 4))) > 0.5
    assert out_of_distribution_rate(calib, rng.normal(0, 1, (300, 4))) < 0.05
    assert out_of_distribution_rate(calib, rng.normal(6, 1, (300, 4))) > 0.9


def test_simulation_is_reproducible():
    a, b = simulate_traffic(CFG), simulate_traffic(CFG)
    assert np.array_equal(a[-1].faithful, b[-1].faithful)


def test_shift_degrades_quality_and_retrieval(traffic):
    _, signals, rolling = traffic
    before, after = slice(14, CFG.shift_day), slice(CFG.shift_day + 8, CFG.days)
    assert np.mean(signals.no_doc_rate[after]) > 3 * np.mean(signals.no_doc_rate[before])
    assert np.mean(rolling.rate[after]) < np.mean(rolling.rate[before]) - 0.05
    assert max(signals.new_topic_share[: CFG.shift_day]) == 0.0


def test_upstream_signals_alert_before_faithfulness(traffic):
    _, signals, rolling = traffic
    alerts = detect_alerts(signals, rolling)
    first = {}
    for a in alerts:
        first.setdefault((a.signal, a.level), a.day)
    assert all(day >= CFG.shift_day for day in first.values())
    assert first[("reranker_psi", "warning")] <= first[("faithfulness", "warning")]
    assert first[("ood_rate", "warning")] <= first[("faithfulness", "warning")]


def test_rolling_interval_contains_the_estimate(traffic):
    _, _, rolling = traffic
    assert all(
        lo <= r <= hi for lo, r, hi in zip(rolling.low, rolling.rate, rolling.high, strict=True)
    )


def test_annotation_queue_is_prioritised_and_capped(traffic):
    days, _, _ = traffic
    queue = annotation_queue(days, capacity_per_day=5)
    per_day = {}
    for item in queue:
        per_day.setdefault(item.day, []).append(item.priority)
    assert all(len(p) <= 5 for p in per_day.values())
    assert all(p == sorted(p) for p in per_day.values())


def test_trace_becomes_a_candidate_that_validates_once_labelled():
    case = load_golden()[0]
    trace = {
        "question": case.question,
        "passages": [p.text for p in case.context],
        "answer": case.answer,
        "judge_score": 1,
        "judge_reasoning": "supported",
    }
    candidate = trace_to_golden_candidate(trace, "prod-0001")
    assert candidate["label_grounded"] is None and "online judge=1" in candidate["notes"]
    labelled = {**candidate, "label_grounded": 1, "category": "grounded"}
    assert GoldenCase.model_validate(labelled).context_text == case.context_text
