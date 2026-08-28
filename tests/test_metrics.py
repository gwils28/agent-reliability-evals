import itertools

import pytest

from agent_evals.golden import load_golden
from agent_evals.judge import JudgeResult
from agent_evals.metrics import (
    confusion,
    gate_flip_probability,
    gate_pass_probability,
    wilson_interval,
)
from agent_evals.stability import StabilityReport, run_stability, stability_items


def test_confusion_counts_with_unfaithful_as_positive_class():
    cm = confusion([1, 1, 0, 0, 0], [1, 0, 0, 0, 1])
    assert (cm.tp, cm.fp, cm.fn, cm.tn) == (2, 1, 1, 1)
    assert cm.recall == pytest.approx(2 / 3)
    assert cm.precision == pytest.approx(2 / 3)
    assert cm.accuracy == pytest.approx(3 / 5)


def test_kappa_reference_values():
    assert confusion([1, 0, 1, 0], [1, 0, 1, 0]).cohen_kappa == 1.0
    # Classic example (Wikipedia): 20 yes/yes, 5 yes/no, 10 no/yes, 15 no/no -> kappa 0.4
    y_true = [1] * 25 + [0] * 25
    y_pred = [1] * 20 + [0] * 5 + [1] * 10 + [0] * 15
    assert confusion(y_true, y_pred).cohen_kappa == pytest.approx(0.4, abs=0.01)


def test_always_yes_judge_has_zero_kappa():
    cm = confusion([1, 1, 0, 0], [1, 1, 1, 1])
    assert cm.recall == 0.0 and cm.cohen_kappa == 0.0


def test_wilson_interval_is_honest_about_small_samples():
    low, high = wilson_interval(11, 11)
    assert high == 1.0 and low < 0.85  # 11/11 cannot certify a rate above 0.85
    low, high = wilson_interval(95, 100)
    assert 0.88 < low < 0.95 < high < 0.99


def test_gate_probabilities():
    assert gate_pass_probability(11, 11, 0.0, 0.85) == 1.0
    assert gate_pass_probability(11, 9, 0.0, 0.85) == 0.0
    assert gate_flip_probability(11, 11, 0.0, 0.85) == 0.0
    # A noisy judge hurts most near the threshold.
    near = gate_flip_probability(11, 10, 0.05, 0.85)
    far = gate_flip_probability(11, 11, 0.05, 0.85)
    assert near > far > 0


class ScriptedBackend:
    """Returns verdicts from a fixed sequence, cycling."""

    model = "scripted"

    def __init__(self, scores):
        self.scores = itertools.cycle(scores)

    def __call__(self, question, context, answer):
        return JudgeResult(score=next(self.scores), reasoning="", source="api")


def test_stability_items_cover_answers_and_degraded_answers():
    items = stability_items(load_golden())
    assert len(items) == 21
    assert all(expected == 0 for item_id, expected, *_ in items if item_id.endswith(":degraded"))


def test_stable_backend_gives_full_consistency(tmp_path):
    golden = load_golden()[:3]
    report = run_stability(golden, n_runs=3, backend=ScriptedBackend([1]))
    assert report.consistency_rate == 1.0 and report.unstable_items == []
    path = report.save(tmp_path / "s.json")
    assert StabilityReport.load(path).consistency_rate == 1.0


def test_flipping_backend_is_detected():
    golden = load_golden()[:2]  # g01, g02: 2 answers + 2 degraded = 4 items
    report = run_stability(golden, n_runs=3, backend=ScriptedBackend([1, 1, 0]))
    assert report.consistency_rate == 0.0
    assert report.items[0].majority == 1
    assert len(report.run_rates()) == 3
