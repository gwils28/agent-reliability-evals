"""Deterministic guardrails: zero LLM call, same input, same output."""

from __future__ import annotations


def guardrail_has_citation(answer: str, context: str) -> bool:
    """True if the answer anchors at least one span of the context."""
    raise NotImplementedError
