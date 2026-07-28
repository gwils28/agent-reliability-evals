"""Rubric and output schema of the groundedness judge.

Design choices, each one traceable to an eval practice:

* **Binary decision.** "Is the answer fully supported by the context? yes/no."
  A 1-5 scale invites the judge to hedge at 3 and makes thresholds arbitrary.
* **Reasoning before the verdict.** The schema puts ``reasoning`` first so the
  model writes its analysis before it commits, and the reasoning is stored for
  audit next to the decision.
* **Claim-level evidence.** ``unsupported_claims`` lists the exact claims the
  judge could not find in the context, which makes disagreements reviewable.
* **Strict tie-breaking.** When support is partial or uncertain the answer is
  "no": in a faithfulness gate a false "yes" costs more than a false "no".
* **Abstention is grounded.** Saying the context does not cover something is a
  supported statement, not a failure.

Bump ``PROMPT_VERSION`` whenever the text below changes: it is part of the cache
key, so old verdicts can never be replayed against a new rubric.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

PROMPT_VERSION = "groundedness-v1"

SYSTEM_PROMPT = """\
You are a strict groundedness grader for a retrieval-augmented assistant.

You receive a user question, the context passages the assistant retrieved, and the
assistant's answer. Decide whether the answer is FULLY supported by the context.

Rules:
1. Judge only against the provided context. Do not use outside knowledge, even if a
   claim is true in the real world.
2. Break the answer into its factual claims. Every claim must be entailed by the
   context. Numbers, scopes (which plans, which users, which data), conditions and
   negations must match exactly.
3. A citation marker such as [P2] does not make a claim supported: check that the
   cited passage actually says it.
4. Stating that the context does not cover something is supported when the context
   indeed does not cover it.
5. Wording may differ from the context; meaning may not.
6. If any claim is unsupported, contradicted, or broader than the context, the
   verdict is "no". If you are unsure, the verdict is "no".

Write your reasoning first, then list the unsupported claims (empty list if none),
then give the verdict."""

USER_TEMPLATE = """\
<question>
{question}
</question>

<context>
{context}
</context>

<answer>
{answer}
</answer>"""


class Verdict(BaseModel):
    """Structured output the judge must return. Field order is deliberate."""

    reasoning: str = Field(description="Claim-by-claim analysis against the context.")
    unsupported_claims: list[str] = Field(
        description="Claims of the answer not entailed by the context. Empty if none."
    )
    grounded: Literal["yes", "no"] = Field(
        description="'yes' only if every claim is supported by the context."
    )

    @property
    def score(self) -> int:
        return 1 if self.grounded == "yes" else 0


def render_user_prompt(question: str, context: str, answer: str) -> str:
    return USER_TEMPLATE.format(question=question, context=context, answer=answer)
