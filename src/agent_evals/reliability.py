"""Reliability metrics for agents: beyond a single attempt.

References:

* ``pass@k`` unbiased estimator: Chen et al. (2021), "Evaluating Large Language
  Models Trained on Code" (HumanEval).
* ``pass^k``: probability that *all* k trials succeed, popularised by τ-bench
  (Yao et al., 2024) and defined as Def. 2 in Khanal, Tao & Zhou (2026),
  "Beyond pass@1: A Reliability Science Framework for Long-Horizon LLM Agents"
  (arXiv:2603.29231).

Every estimator takes ``n`` trials of which ``c`` succeeded.
"""

from __future__ import annotations

import math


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
