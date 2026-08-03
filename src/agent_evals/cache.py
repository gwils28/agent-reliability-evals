"""Versioned verdict cache for the LLM judge.

One JSONL file per rubric version under ``data/judge_cache/``. Each line is a
verdict with its provenance (model, source, timestamp). The key hashes the rubric
version and the exact inputs, *not* the model: switching the judge model is a
deliberate refresh (``--mode live``), not a silent cache miss.

Why commit the cache to git?

* CI and the documentation build replay it: no API key, no cost, no flakiness.
* A verdict change shows up as a diff in review, like any other test fixture.
* It is the audit trail: every gate decision can be traced to a stored reasoning.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

from agent_evals.golden import DATA_DIR
from agent_evals.judge import JudgeResult
from agent_evals.judge_prompt import PROMPT_VERSION

CACHE_DIR = DATA_DIR / "judge_cache"


def cache_key(
    question: str, context: str, answer: str, prompt_version: str = PROMPT_VERSION
) -> str:
    payload = json.dumps(
        {"v": prompt_version, "q": question, "c": context, "a": answer},
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


class VerdictCache:
    """Append-only JSONL store; on duplicate keys the last record wins."""

    def __init__(self, path: str | Path | None = None, prompt_version: str = PROMPT_VERSION):
        self.prompt_version = prompt_version
        self.path = Path(path) if path else CACHE_DIR / f"{prompt_version}.jsonl"
        self._records: dict[str, dict] = {}
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    record = json.loads(line)
                    self._records[record["key"]] = record

    def __len__(self) -> int:
        return len(self._records)

    def __contains__(self, key: str) -> bool:
        return key in self._records

    def __iter__(self) -> Iterator[dict]:
        return iter(self._records.values())

    def key(self, question: str, context: str, answer: str) -> str:
        return cache_key(question, context, answer, self.prompt_version)

    def get(self, key: str) -> JudgeResult | None:
        record = self._records.get(key)
        if record is None:
            return None
        return JudgeResult(
            score=int(record["score"]),
            reasoning=record["reasoning"],
            unsupported_claims=tuple(record.get("unsupported_claims", ())),
            model=record["model"],
            source="seed" if record.get("source") == "seed" else "cache",
            prompt_version=record["prompt_version"],
        )

    def put(self, key: str, result: JudgeResult, case_id: str | None = None) -> None:
        record = {
            "key": key,
            "case_id": case_id,
            "prompt_version": self.prompt_version,
            "score": result.score,
            "reasoning": result.reasoning,
            "unsupported_claims": list(result.unsupported_claims),
            "model": result.model,
            "source": "seed" if result.source == "seed" else "api",
            "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        }
        self._records[key] = record
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
