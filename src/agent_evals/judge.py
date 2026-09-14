"""LLM-as-judge for groundedness, backed by the Anthropic API.

Current Claude models accept no sampling parameters (``temperature`` returns a
400), so "temperature 0" is not available as a reproducibility lever. This module
gets reproducibility from three other places instead:

1. a strict structured output (:class:`~agent_evals.judge_prompt.Verdict`),
   validated by the SDK, so the decision is always a clean ``yes``/``no``;
2. a low effort setting, which keeps the judge's reasoning short and focused;
3. a verdict cache keyed by rubric version and inputs (see :mod:`agent_evals.cache`),
   so a given case is judged once and replayed byte-for-byte afterwards.

How stable the *live* judge is across repeated calls is then a measured quantity,
not an assumption: see :mod:`agent_evals.stability`.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Literal

from agent_evals.judge_prompt import (
    PROMPT_VERSION,
    SYSTEM_PROMPT,
    Verdict,
    render_user_prompt,
)

DEFAULT_MODEL = os.environ.get("AGENT_EVALS_JUDGE_MODEL", "claude-opus-5-5")
DEFAULT_EFFORT = os.environ.get("AGENT_EVALS_JUDGE_EFFORT", "low")
FALLBACK_BETA = "server-side-fallback-2026-07-01"

Source = Literal["api", "cache", "seed"]


def normalise_text(text: str) -> str:
    """Replace the em dash (banned in every repository file) with a plain hyphen.

    Model prose often contains it, and verdicts are committed as JSONL fixtures.
    """
    return text.replace(chr(0x2014), "-")


class JudgeError(RuntimeError):
    """The judge could not produce a verdict (refusal, API error, invalid output)."""


@dataclass(frozen=True)
class JudgeResult:
    """A verdict plus the provenance needed to audit it."""

    score: int
    reasoning: str
    unsupported_claims: tuple[str, ...] = ()
    model: str = DEFAULT_MODEL
    source: Source = "api"
    prompt_version: str = PROMPT_VERSION
    usage: dict[str, int] = field(default_factory=dict, compare=False)

    @classmethod
    def from_verdict(cls, verdict: Verdict, *, model: str, source: Source, **kw) -> JudgeResult:
        return cls(
            score=verdict.score,
            reasoning=normalise_text(verdict.reasoning),
            unsupported_claims=tuple(normalise_text(c) for c in verdict.unsupported_claims),
            model=model,
            source=source,
            **kw,
        )


class AnthropicJudge:
    """Calls Claude once per case and parses the verdict into :class:`Verdict`.

    Server-side refusal fallbacks are enabled (``fallbacks="default"``): if the
    primary model declines a case, the API re-runs it on a fallback model inside
    the same call, and the model that actually answered is recorded.
    """

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        effort: str = DEFAULT_EFFORT,
        max_tokens: int = 4096,
        client=None,
    ) -> None:
        self.model = model
        self.effort = effort
        self.max_tokens = max_tokens
        self._client = client

    @property
    def client(self):
        if self._client is None:
            import anthropic  # imported lazily: replay mode never needs it

            self._client = anthropic.Anthropic()
        return self._client

    def __call__(self, question: str, context: str, answer: str) -> JudgeResult:
        import anthropic

        try:
            response = self.client.beta.messages.parse(
                model=self.model,
                max_tokens=self.max_tokens,
                system=SYSTEM_PROMPT,
                messages=[
                    {"role": "user", "content": render_user_prompt(question, context, answer)}
                ],
                output_format=Verdict,
                output_config={"effort": self.effort},
                betas=[FALLBACK_BETA],
                fallbacks="default",
            )
        except anthropic.AuthenticationError as exc:
            raise JudgeError(
                "No valid Anthropic credentials: set ANTHROPIC_API_KEY or run "
                "`ant auth login`, or use --mode replay."
            ) from exc
        except anthropic.BadRequestError as exc:
            raise JudgeError(f"Judge request rejected: {exc}") from exc
        except anthropic.RateLimitError as exc:  # the SDK already retried with backoff
            raise JudgeError("Rate limited after retries; retry later.") from exc
        except anthropic.APIStatusError as exc:
            raise JudgeError(f"Anthropic API error {exc.status_code}: {exc}") from exc
        except anthropic.APIConnectionError as exc:
            raise JudgeError(f"Cannot reach the Anthropic API: {exc}") from exc

        if response.stop_reason == "refusal":
            raise JudgeError(f"Judge declined the case: {response.stop_details}")
        if response.stop_reason == "max_tokens":
            raise JudgeError("Judge output truncated (max_tokens); raise max_tokens.")
        verdict = response.parsed_output
        if verdict is None:
            raise JudgeError("Judge returned no parsable verdict.")

        usage = {
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,
        }
        return JudgeResult.from_verdict(verdict, model=response.model, source="api", usage=usage)
