import math

import pytest

from agent_evals.reliability import (
    decay_slope,
    entropy_trace,
    graceful_degradation_score,
    meltdown_onset,
    pass_at_k,
    pass_at_k_iid,
    pass_hat_k,
    pass_hat_k_iid,
    reliability_decay_curve,
    tool_entropy,
    variance_amplification_factor,
)


def test_k1_both_metrics_equal_the_success_rate():
    assert pass_at_k(10, 7, 1) == pytest.approx(0.7)
    assert pass_hat_k(10, 7, 1) == pytest.approx(0.7)


def test_anthropic_worked_example_75_percent_over_3_trials():
    # "Demystifying evals": 75% per-trial success, 3 trials -> pass^3 = 0.75^3 ~ 42%
    assert pass_hat_k_iid(0.75, 3) == pytest.approx(0.421875)


def test_estimators_bracket_the_iid_values_for_large_n():
    n, c, k = 1000, 750, 3
    assert pass_hat_k(n, c, k) == pytest.approx(pass_hat_k_iid(0.75, k), abs=2e-3)
    assert pass_at_k(n, c, k) == pytest.approx(pass_at_k_iid(0.75, k), abs=2e-3)


def test_pass_at_k_rises_and_pass_hat_k_falls_with_k():
    at = [pass_at_k(10, 6, k) for k in range(1, 11)]
    hat = [pass_hat_k(10, 6, k) for k in range(1, 11)]
    assert at == sorted(at) and hat == sorted(hat, reverse=True)
    assert at[-1] == 1.0 and hat[-1] == 0.0


def test_edge_cases():
    assert pass_at_k(5, 0, 3) == 0.0
    assert pass_hat_k(5, 5, 5) == 1.0
    with pytest.raises(ValueError):
        pass_at_k(3, 4, 1)
    with pytest.raises(ValueError):
        pass_hat_k(3, 2, 4)


def test_rdc_and_slope():
    rdc = reliability_decay_curve({"short": [(3, 3), (3, 3)], "long": [(3, 3), (3, 0)]}, k=3)
    assert rdc == {"short": 1.0, "long": 0.5}
    assert decay_slope([0.8, 0.6, 0.4]) == pytest.approx(-0.2)
    assert decay_slope([0.5, 0.5, 0.5]) == 0.0


def test_vaf():
    assert variance_amplification_factor([0, 1, 0, 1], [0.4, 0.6, 0.4, 0.6]) == pytest.approx(25)
    with pytest.raises(ValueError):
        variance_amplification_factor([0, 1], [0.5, 0.5])


def test_gds_gives_partial_credit():
    assert graceful_degradation_score([0.5, 0.3, 0.2], [True, True, False]) == pytest.approx(0.8)
    with pytest.raises(ValueError, match="sum to 1"):
        graceful_degradation_score([0.5, 0.4], [True, True])


def test_tool_entropy_bounds():
    assert tool_entropy(["a"] * 5, 4) == 0.0
    assert tool_entropy(list("abcde"), 4) == pytest.approx(math.log2(5))
    assert len(entropy_trace(list("aab"))) == 3


def test_focused_agent_never_melts_down():
    assert meltdown_onset(["search", "read"] * 20) is None


def test_meltdown_detected_when_tool_use_becomes_erratic():
    focused = ["search", "read", "search", "read", "edit"] * 3
    erratic = ["search", "edit", "run", "read", "browse", "write", "run", "search"]
    onset = meltdown_onset(focused + erratic)
    assert onset is not None and onset >= len(focused)
