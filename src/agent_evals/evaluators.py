"""The two evaluators of the harness, behind the signatures of the study plan.

* :func:`judge_groundedness`: LLM-as-judge, binary, cached.
* :func:`guardrail_has_citation`: deterministic, re-exported from :mod:`guardrails`.
"""

from __future__ import annotations

from typing import Literal

from agent_evals.cache import VerdictCache
from agent_evals.guardrails import guardrail_has_citation
from agent_evals.judge import AnthropicJudge, JudgeError, JudgeResult

Mode = Literal["auto", "replay", "live"]

__all__ = [
    "CacheMissError",
    "CachedJudge",
    "guardrail_has_citation",
    "judge_groundedness",
]


class CacheMissError(JudgeError):
    """Replay mode found no stored verdict for a case."""


class CachedJudge:
    """Judge with a verdict cache in front of the API.

    Modes:

    * ``replay``: cache only. A miss raises :class:`CacheMissError`. Used by CI and
      the docs build, which must never call a paid API.
    * ``live``: always call the API and store the fresh verdict. Used to refresh the
      cache after a rubric or model change, and by the stability protocol.
    * ``auto`` (default): replay when possible, call the API on a miss.
    """

    def __init__(
        self,
        mode: Mode = "auto",
        cache: VerdictCache | None = None,
        backend: AnthropicJudge | None = None,
    ) -> None:
        if mode not in ("auto", "replay", "live"):
            raise ValueError(f"unknown mode {mode!r}")
        self.mode = mode
        self.cache = cache if cache is not None else VerdictCache()
        self.backend = backend if backend is not None else AnthropicJudge()

    def __call__(
        self, question: str, context: str, answer: str, case_id: str | None = None
    ) -> JudgeResult:
        key = self.cache.key(question, context, answer)
        if self.mode != "live":
            hit = self.cache.get(key)
            if hit is not None:
                return hit
            if self.mode == "replay":
                raise CacheMissError(
                    f"no cached verdict for case {case_id or key}: run once with "
                    "--mode live (Anthropic credentials needed) to judge it"
                )
        result = self.backend(question, context, answer)
        self.cache.put(key, result, case_id=case_id)
        return result


_default_judge: CachedJudge | None = None


def judge_groundedness(
    question: str, context: str, answer: str, judge: CachedJudge | None = None
) -> tuple[int, str]:
    """Return ``(0|1, reasoning)``. Binary rubric, structured JSON output, cached."""
    global _default_judge
    if judge is None:
        _default_judge = _default_judge or CachedJudge()
        judge = _default_judge
    result = judge(question, context, answer)
    return result.score, result.reasoning
