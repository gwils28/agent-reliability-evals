"""Agreement and uncertainty metrics shared by the offline and online evaluations.

Convention: the *positive* class of the confusion matrix is "not grounded"
(label 0), because what an evaluator is asked to detect is the hallucination.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Confusion:
    """2x2 confusion matrix, positive class = not grounded."""

    tp: int  # unfaithful, flagged
    fp: int  # faithful, flagged (false alarm)
    fn: int  # unfaithful, missed (the costly error)
    tn: int  # faithful, passed

    @property
    def n(self) -> int:
        return self.tp + self.fp + self.fn + self.tn

    @property
    def accuracy(self) -> float:
        return (self.tp + self.tn) / self.n

    @property
    def recall(self) -> float:
        """Share of unfaithful answers the evaluator catches."""
        return self.tp / (self.tp + self.fn) if self.tp + self.fn else 1.0

    @property
    def precision(self) -> float:
        """Share of flags that are real problems."""
        return self.tp / (self.tp + self.fp) if self.tp + self.fp else 1.0

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if p + r else 0.0

    @property
    def cohen_kappa(self) -> float:
        """Agreement corrected for chance: 1 perfect, 0 chance level, < 0 worse than chance."""
        n = self.n
        p_obs = self.accuracy
        p_flag = (self.tp + self.fp) / n * (self.tp + self.fn) / n
        p_pass = (self.tn + self.fn) / n * (self.tn + self.fp) / n
        p_exp = p_flag + p_pass
        return 1.0 if p_exp == 1 else (p_obs - p_exp) / (1 - p_exp)


def confusion(y_true: Sequence[int], y_pred: Sequence[int]) -> Confusion:
    """Build the matrix from labels where 1 = grounded and 0 = not grounded."""
    if len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred must have the same length")
    pairs = list(zip(y_true, y_pred, strict=True))
    return Confusion(
        tp=sum(t == 0 and p == 0 for t, p in pairs),
        fp=sum(t == 1 and p == 0 for t, p in pairs),
        fn=sum(t == 0 and p == 1 for t, p in pairs),
        tn=sum(t == 1 and p == 1 for t, p in pairs),
    )


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion (well behaved near 0 and 1)."""
    if n == 0:
        return (0.0, 1.0)
    p = successes / n
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def _binom_pmf(n: int, p: float) -> list[float]:
    return [math.comb(n, k) * p**k * (1 - p) ** (n - k) for k in range(n + 1)]


def gate_pass_probability(
    n_positives: int, n_truly_faithful: int, flip_rate: float, threshold: float
) -> float:
    """P(gate passes) when the judge flips each verdict independently with ``flip_rate``.

    The observed number of "grounded" verdicts is Bin(m, 1 - eps) + Bin(n - m, eps),
    with m truly faithful answers among n positives.
    """
    a = _binom_pmf(n_truly_faithful, 1 - flip_rate)
    b = _binom_pmf(n_positives - n_truly_faithful, flip_rate)
    total = [0.0] * (n_positives + 1)
    for i, pa in enumerate(a):
        for j, pb in enumerate(b):
            total[i + j] += pa * pb
    return sum(p for k, p in enumerate(total) if k / n_positives >= threshold)


def gate_flip_probability(
    n_positives: int, n_truly_faithful: int, flip_rate: float, threshold: float
) -> float:
    """P(two independent runs of the gate disagree): 2q(1-q)."""
    q = gate_pass_probability(n_positives, n_truly_faithful, flip_rate, threshold)
    return 2 * q * (1 - q)
