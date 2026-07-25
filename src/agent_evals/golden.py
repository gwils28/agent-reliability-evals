"""Golden set schema and loader.

A golden case freezes one interaction of a RAG agent: the question, the passages
the retriever returned, the answer the agent produced, and a human label saying
whether the answer is fully supported by those passages.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
DEFAULT_GOLDEN_PATH = DATA_DIR / "golden" / "golden_set.jsonl"

Category = Literal[
    "grounded",  # supported, cites the context
    "grounded_no_citation",  # supported, but anchors nothing: the guardrail must fail it
    "trap_unsupported",  # adds a plausible fact absent from the context
    "trap_contradiction",  # states the opposite of the context
    "trap_extrapolation",  # generalises beyond what the context says
]

TRAP_CATEGORIES = {"trap_unsupported", "trap_contradiction", "trap_extrapolation"}


class Passage(BaseModel):
    """One retrieved chunk, identified by a stable marker such as ``P1``."""

    id: str = Field(pattern=r"^P\d+$")
    text: str = Field(min_length=1)


class GoldenCase(BaseModel):
    """One labelled interaction of the agent under test."""

    id: str
    question: str = Field(min_length=1)
    context: list[Passage] = Field(min_length=1)
    answer: str = Field(min_length=1)
    label_grounded: Literal[0, 1]
    category: Category
    degraded_answer: str | None = None
    notes: str = ""

    @field_validator("context")
    @classmethod
    def _unique_passage_ids(cls, passages: list[Passage]) -> list[Passage]:
        ids = [p.id for p in passages]
        if len(ids) != len(set(ids)):
            raise ValueError(f"duplicate passage ids: {ids}")
        return passages

    @model_validator(mode="after")
    def _label_matches_category(self) -> GoldenCase:
        expected = 0 if self.category in TRAP_CATEGORIES else 1
        if self.label_grounded != expected:
            raise ValueError(
                f"{self.id}: category {self.category!r} implies label {expected}, "
                f"got {self.label_grounded}"
            )
        return self

    @property
    def is_trap(self) -> bool:
        return self.category in TRAP_CATEGORIES

    @property
    def context_text(self) -> str:
        """Context rendered the way the agent saw it: one ``[Pn] text`` line per passage."""
        return format_context(self.context)


def format_context(passages: list[Passage]) -> str:
    return "\n".join(f"[{p.id}] {p.text}" for p in passages)


def load_golden(path: str | Path = DEFAULT_GOLDEN_PATH) -> list[GoldenCase]:
    """Load and validate a JSONL golden set. Raises on any invalid line or duplicate id."""
    cases: list[GoldenCase] = []
    with Path(path).open(encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, start=1):
            if not line.strip():
                continue
            try:
                cases.append(GoldenCase.model_validate(json.loads(line)))
            except Exception as exc:  # re-raise with the location of the bad line
                raise ValueError(f"{path}:{lineno}: {exc}") from exc
    ids = [c.id for c in cases]
    if len(ids) != len(set(ids)):
        raise ValueError(f"duplicate case ids in {path}")
    return cases
