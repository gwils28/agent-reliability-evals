"""Stability protocol for the LLM judge: same inputs, repeated live calls.

Sampling parameters are not available on current Claude models, so the judge's
determinism cannot be configured: it has to be measured. The protocol judges
every item ``n_runs`` times *without* the cache and reports, per item, whether
all verdicts agree. A judge is "idempotent" on the suite when every item gets the
same verdict on every run, i.e. ``consistency_rate == 1``.

This costs ``n_items * n_runs`` API calls: run it deliberately, not in CI.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from agent_evals.golden import DATA_DIR, GoldenCase
from agent_evals.judge import AnthropicJudge

REPORTS_DIR = DATA_DIR.parent / "reports"
DEFAULT_STABILITY_PATH = REPORTS_DIR / "stability.json"


@dataclass
class ItemStability:
    item_id: str
    expected: int
    scores: list[int]

    @property
    def consistent(self) -> bool:
        return len(set(self.scores)) == 1

    @property
    def majority(self) -> int:
        return int(sum(self.scores) * 2 > len(self.scores))


@dataclass
class StabilityReport:
    model: str
    n_runs: int
    items: list[ItemStability]
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat(timespec="seconds"))

    @property
    def consistency_rate(self) -> float:
        return sum(i.consistent for i in self.items) / len(self.items)

    @property
    def unstable_items(self) -> list[str]:
        return [i.item_id for i in self.items if not i.consistent]

    def run_rates(self, positives_only: bool = True) -> list[float]:
        """Share of items judged grounded, per run (faithfulness when ``positives_only``)."""
        items = [i for i in self.items if i.expected == 1] if positives_only else self.items
        return [sum(i.scores[r] for i in items) / len(items) for r in range(self.n_runs)]

    def to_dict(self) -> dict:
        return {
            "model": self.model,
            "n_runs": self.n_runs,
            "created_at": self.created_at,
            "consistency_rate": self.consistency_rate,
            "unstable_items": self.unstable_items,
            "items": [asdict(i) for i in self.items],
        }

    def save(self, path: str | Path = DEFAULT_STABILITY_PATH) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2) + "\n")
        return path

    @classmethod
    def load(cls, path: str | Path = DEFAULT_STABILITY_PATH) -> StabilityReport:
        data = json.loads(Path(path).read_text())
        items = [ItemStability(**i) for i in data["items"]]
        return cls(data["model"], data["n_runs"], items, data["created_at"])


def stability_items(golden: list[GoldenCase]) -> list[tuple[str, int, GoldenCase, str]]:
    """Every answer and degraded answer, with the verdict a correct judge should give."""
    items = []
    for case in golden:
        items.append((f"{case.id}:answer", case.label_grounded, case, case.answer))
        if case.degraded_answer:
            items.append((f"{case.id}:degraded", 0, case, case.degraded_answer))
    return items


def run_stability(
    golden: list[GoldenCase], n_runs: int = 3, backend: AnthropicJudge | None = None
) -> StabilityReport:
    """Judge every item ``n_runs`` times with live calls (no cache)."""
    backend = backend or AnthropicJudge()
    results = []
    model = getattr(backend, "model", "unknown")
    for item_id, expected, case, answer in stability_items(golden):
        scores = [backend(case.question, case.context_text, answer).score for _ in range(n_runs)]
        results.append(ItemStability(item_id, expected, scores))
    return StabilityReport(model=model, n_runs=n_runs, items=results)
