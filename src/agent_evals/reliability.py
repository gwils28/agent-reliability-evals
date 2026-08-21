"""Reliability metrics for agents: beyond a single attempt.

References:

* ``pass@k`` unbiased estimator: Chen et al. (2021), "Evaluating Large Language
  Models Trained on Code" (HumanEval).
* ``pass^k``: probability that *all* k trials succeed, popularised by τ-bench
  (Yao et al., 2024) and defined as Def. 2 in Khanal, Tao & Zhou (2026),
  "Beyond pass@1: A Reliability Science Framework for Long-Horizon LLM Agents"
  (arXiv:2603.29231), together with RDC, VAF, GDS and MOP implemented below.

Every estimator takes ``n`` trials of which ``c`` succeeded.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from statistics import mean, pvariance


def _check(n: int, c: int, k: int) -> None:
    if not (0 <= c <= n):
        raise ValueError(f"need 0 <= c <= n, got c={c}, n={n}")
    if not (1 <= k <= n):
        raise ValueError(f"need 1 <= k <= n, got k={k}, n={n}")


def pass_at_k(n: int, c: int, k: int) -> float:
    """Unbiased estimate of P(at least one of k trials succeeds): 1 - C(n-c,k)/C(n,k)."""
    _check(n, c, k)
    if n - c < k:
        return 1.0
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


def pass_hat_k(n: int, c: int, k: int) -> float:
    """Unbiased estimate of P(all k trials succeed): C(c,k)/C(n,k)."""
    _check(n, c, k)
    return math.comb(c, k) / math.comb(n, k)


def pass_at_k_iid(p: float, k: int) -> float:
    """``pass@k`` when trials are independent with success probability ``p``."""
    return 1.0 - (1.0 - p) ** k


def pass_hat_k_iid(p: float, k: int) -> float:
    """``pass^k`` when trials are independent with success probability ``p``: p**k."""
    return p**k


# --- duration buckets -----------------------------------------------------------


def reliability_decay_curve(
    trials_by_bucket: Mapping[str, Sequence[tuple[int, int]]], k: int
) -> dict[str, float]:
    """RDC (Def. 3): mean ``pass^k`` over the tasks of each duration bucket.

    ``trials_by_bucket[bucket]`` lists ``(n, c)`` per task. A flat curve means the
    agent is as consistent on long tasks as on short ones.
    """
    return {
        bucket: mean(pass_hat_k(n, c, k) for n, c in tasks)
        for bucket, tasks in trials_by_bucket.items()
    }


def decay_slope(values: Sequence[float]) -> float:
    """Least-squares slope of ``values`` against their bucket index (0, 1, 2, ...)."""
    xs = range(len(values))
    x_bar, y_bar = mean(xs), mean(values)
    num = sum((x - x_bar) * (y - y_bar) for x, y in zip(xs, values, strict=True))
    den = sum((x - x_bar) ** 2 for x in xs)
    return num / den


def variance_amplification_factor(
    pass1_long: Sequence[float], pass1_short: Sequence[float]
) -> float:
    """VAF (Def. 4): variance of per-task pass@1 on long tasks over that on short tasks.

    VAF > 1: outcomes spread out as tasks get longer. The paper reads high VAF in
    strong models as a capability signature (some long tasks solved, some not)
    rather than as instability.
    """
    short = pvariance(pass1_short)
    if short == 0:
        raise ValueError("variance on short tasks is zero: VAF undefined")
    return pvariance(pass1_long) / short


def graceful_degradation_score(weights: Sequence[float], completed: Sequence[bool]) -> float:
    """GDS (Def. 5): criticality-weighted share of subtasks completed correctly.

    Partial credit: an agent that finishes 3 of 4 subtasks scores well above an
    agent that finishes none, where binary success would score both 0.
    """
    if len(weights) != len(completed):
        raise ValueError("weights and completed must have the same length")
    if not math.isclose(sum(weights), 1.0, abs_tol=1e-9):
        raise ValueError(f"weights must sum to 1, got {sum(weights)}")
    return sum(w for w, ok in zip(weights, completed, strict=True) if ok)


# --- meltdown onset -------------------------------------------------------------


def tool_entropy(actions: Sequence[str], t: int, w: int = 5) -> float:
    """Shannon entropy (bits) of tool usage over the ``w`` actions ending at step ``t``."""
    window = actions[max(0, t - w + 1) : t + 1]
    counts: dict[str, int] = {}
    for a in window:
        counts[a] = counts.get(a, 0) + 1
    total = len(window)
    return -sum((n / total) * math.log2(n / total) for n in counts.values())


def entropy_trace(actions: Sequence[str], w: int = 5) -> list[float]:
    return [tool_entropy(actions, t, w) for t in range(len(actions))]


def meltdown_onset(
    actions: Sequence[str], w: int = 5, theta: float = 1.711, delta: float = 0.0
) -> int | None:
    """MOP (Def. 6): first step where tool-usage entropy exceeds ``theta`` and is rising.

    Rising means ``H(t) - H(t - w) > delta``. Returns ``None`` (the paper's MOP = ∞)
    when no meltdown is detected. Defaults are the paper's calibrated values
    (w = 5, H* = 1.711 bits, δ* = 0).
    """
    h = entropy_trace(actions, w)
    for t in range(w, len(actions)):
        if h[t] > theta and h[t] - h[t - w] > delta:
            return t
    return None


# --- reported results and examples used by the documentation ---------------------

BUCKETS = ("short", "medium", "long", "very_long")

#: Khanal et al. (2026), ReAct scaffold, mean over 10 models.
#: Table 8 (mean pass@1, %) and Table 9 (mean GDS), by duration bucket.
KHANAL_2026_REPORTED = {
    "pass1": (0.763, 0.598, 0.505, 0.521),
    "gds": (0.81, 0.66, 0.61, 0.59),
}


def example_trajectory() -> list[str]:
    """A synthetic 30-step tool trace: focused work, then an erratic loop."""
    focused = ["search", "read", "read", "edit"] * 4  # 3 tools: entropy stays <= 1.52 bits
    erratic = [
        "search",
        "edit",
        "browse",
        "run_tests",
        "read",
        "write",
        "browse",
        "edit",
        "search",
        "write",
        "run_tests",
        "browse",
    ]
    return focused + erratic
