"""Offline eval harness: score a golden set, aggregate, gate a threshold.

Two populations live in the golden set and play different roles:

* **Positives** (``label_grounded == 1``): what the agent is expected to answer
  faithfully. ``faithfulness_rate`` is measured on them, and it is the metric the
  release gate checks.
* **Traps** (``label_grounded == 0``): known-bad answers, kept to prove the judge
  can say "no". If the judge lets a trap through, the evaluator itself is broken
  and the faithfulness number cannot be trusted.

Exit codes of :func:`run_eval`:

* ``0``: gate passed;
* ``1``: ``faithfulness_rate`` below the threshold (the agent regressed);
* ``2``: the judge missed at least one trap (the evaluator is invalid).
"""

from __future__ import annotations

import sys
from dataclasses import asdict, dataclass, field

from agent_evals.evaluators import CachedJudge
from agent_evals.golden import GoldenCase
from agent_evals.guardrails import check_citations

EXIT_OK, EXIT_BELOW_THRESHOLD, EXIT_INVALID_EVALUATOR = 0, 1, 2


@dataclass(frozen=True)
class CaseResult:
    case_id: str
    category: str
    label: int
    degraded: bool
    judge_score: int
    judge_reasoning: str
    unsupported_claims: tuple[str, ...]
    judge_source: str
    citation_passed: bool
    citation_reason: str

    @property
    def is_trap(self) -> bool:
        return self.label == 0

    @property
    def judge_agrees(self) -> bool:
        """For a degraded positive the expected verdict becomes 0."""
        expected = 0 if (self.is_trap or self.degraded) else 1
        return self.judge_score == expected

    @property
    def passed(self) -> bool:
        """A positive passes when judged grounded *and* anchored by a citation."""
        return self.judge_score == 1 and self.citation_passed


@dataclass
class EvalReport:
    threshold: float
    results: list[CaseResult]
    degraded_ids: list[str] = field(default_factory=list)

    @property
    def positives(self) -> list[CaseResult]:
        return [r for r in self.results if not r.is_trap]

    @property
    def traps(self) -> list[CaseResult]:
        return [r for r in self.results if r.is_trap]

    @property
    def faithfulness_rate(self) -> float:
        pos = self.positives
        return sum(r.judge_score for r in pos) / len(pos) if pos else 0.0

    @property
    def citation_pass_rate(self) -> float:
        return sum(r.citation_passed for r in self.results) / len(self.results)

    @property
    def trap_detection_rate(self) -> float:
        traps = self.traps
        return sum(r.judge_score == 0 for r in traps) / len(traps) if traps else 1.0

    @property
    def case_pass_rate(self) -> float:
        pos = self.positives
        return sum(r.passed for r in pos) / len(pos) if pos else 0.0

    @property
    def exit_code(self) -> int:
        if self.trap_detection_rate < 1.0:
            return EXIT_INVALID_EVALUATOR
        if self.faithfulness_rate < self.threshold:
            return EXIT_BELOW_THRESHOLD
        return EXIT_OK

    def summary(self) -> dict:
        return {
            "n_cases": len(self.results),
            "n_positives": len(self.positives),
            "n_traps": len(self.traps),
            "degraded_ids": self.degraded_ids,
            "faithfulness_rate": round(self.faithfulness_rate, 4),
            "citation_pass_rate": round(self.citation_pass_rate, 4),
            "trap_detection_rate": round(self.trap_detection_rate, 4),
            "case_pass_rate": round(self.case_pass_rate, 4),
            "threshold": self.threshold,
            "exit_code": self.exit_code,
        }

    def to_dict(self) -> dict:
        return {"summary": self.summary(), "results": [asdict(r) for r in self.results]}


def degrade(golden: list[GoldenCase], k: int) -> tuple[list[GoldenCase], list[str]]:
    """Swap the answer of the first ``k`` positives for their ``degraded_answer``.

    Simulates a release that got worse: the questions and contexts are unchanged,
    only the agent's answers now contain unsupported claims.
    """
    candidates = [c for c in golden if not c.is_trap and c.degraded_answer]
    if k > len(candidates):
        raise ValueError(f"only {len(candidates)} cases have a degraded answer, asked for {k}")
    chosen = {c.id for c in candidates[:k]}
    cases = [
        c.model_copy(update={"answer": c.degraded_answer}) if c.id in chosen else c for c in golden
    ]
    return cases, [c.id for c in golden if c.id in chosen]


def evaluate(
    golden: list[GoldenCase],
    judge: CachedJudge | None = None,
    threshold: float = 0.85,
    n_degraded: int = 0,
) -> EvalReport:
    """Score every case with both evaluators. Never exits: use :func:`run_eval` for gating."""
    judge = judge or CachedJudge()
    golden, degraded_ids = degrade(golden, n_degraded) if n_degraded else (golden, [])
    results = []
    for case in golden:
        context = case.context_text
        # Both evaluators always run. Skipping the judge when the guardrail fails
        # saves a call but conflates two metrics: a faithful, uncited answer would
        # count as unfaithful. The case still fails through ``CaseResult.passed``.
        citation = check_citations(case.answer, context)
        verdict = judge(case.question, context, case.answer, case_id=case.id)
        results.append(
            CaseResult(
                case_id=case.id,
                category=case.category,
                label=case.label_grounded,
                degraded=case.id in degraded_ids,
                judge_score=verdict.score,
                judge_reasoning=verdict.reasoning,
                unsupported_claims=verdict.unsupported_claims,
                judge_source=verdict.source,
                citation_passed=citation.passed,
                citation_reason=citation.reason,
            )
        )
    return EvalReport(threshold=threshold, results=results, degraded_ids=degraded_ids)


def format_report(report: EvalReport) -> str:
    lines = [
        f"{'case':<6} {'category':<22} {'label':>5} {'judge':>5} {'cite':>5}  status",
        "-" * 60,
    ]
    for r in report.results:
        status = "ok" if (r.passed if not r.is_trap else r.judge_score == 0) else "FAIL"
        tag = " (degraded)" if r.degraded else ""
        lines.append(
            f"{r.case_id:<6} {r.category:<22} {r.label:>5} {r.judge_score:>5} "
            f"{'yes' if r.citation_passed else 'no':>5}  {status}{tag}"
        )
    s = report.summary()
    lines += [
        "-" * 60,
        f"faithfulness_rate   {s['faithfulness_rate']:.3f}  (gate >= {report.threshold})",
        f"citation_pass_rate  {s['citation_pass_rate']:.3f}  (all cases)",
        f"trap_detection_rate {s['trap_detection_rate']:.3f}  (traps, must be 1.000)",
    ]
    failed = [r for r in report.positives if not r.passed] + [
        r for r in report.traps if r.judge_score == 1
    ]
    if failed:
        lines += ["", "Failed cases:"]
        for r in failed:
            lines.append(f"- {r.case_id}: judge={r.judge_score} citation={r.citation_reason}")
            lines.append(f"    reasoning: {r.judge_reasoning}")
            for claim in r.unsupported_claims:
                lines.append(f"    unsupported: {claim}")
    return "\n".join(lines)


def gate_message(report: EvalReport) -> str:
    rate, threshold = report.faithfulness_rate, report.threshold
    if report.exit_code == EXIT_INVALID_EVALUATOR:
        return "GATE: INVALID evaluator (a trap was judged grounded)"
    if report.exit_code == EXIT_BELOW_THRESHOLD:
        return f"GATE: FAIL faithfulness_rate {rate:.3f} < {threshold}"
    return f"GATE: PASS faithfulness_rate {rate:.3f} >= {threshold}"


def run_eval(
    golden: list[GoldenCase], threshold: float = 0.85, judge=None, n_degraded: int = 0
) -> EvalReport:
    """Score, aggregate, print failures, and exit non-zero when the gate fails."""
    report = evaluate(golden, judge=judge, threshold=threshold, n_degraded=n_degraded)
    print(format_report(report))
    code = report.exit_code
    print(f"\n{gate_message(report)}", file=sys.stderr if code else sys.stdout)
    if code:
        sys.exit(code)
    return report


# --- analyses used by the documentation ------------------------------------------


def degradation_points(golden, judge, threshold: float = 0.85) -> list[tuple[int, float]]:
    """``(k, faithfulness_rate)`` for every possible number of degraded answers."""
    k_max = sum(1 for c in golden if not c.is_trap and c.degraded_answer)
    return [
        (k, evaluate(golden, judge=judge, threshold=threshold, n_degraded=k).faithfulness_rate)
        for k in range(k_max + 1)
    ]


def evaluator_coverage(golden, judge) -> dict[str, dict[str, tuple[int, int]]]:
    """How many cases of each failure mode each evaluator flags: ``(flagged, total)``."""
    base = evaluate(golden, judge=judge)
    k_max = sum(1 for c in golden if not c.is_trap and c.degraded_answer)
    worst = evaluate(golden, judge=judge, n_degraded=k_max)
    groups = {
        "traps": base.traps,
        "uncited": [r for r in base.results if r.category == "grounded_no_citation"],
        "degraded": [r for r in worst.results if r.degraded],
    }
    return {
        mode: {
            "judge": (sum(r.judge_score == 0 for r in rs), len(rs)),
            "citation": (sum(not r.citation_passed for r in rs), len(rs)),
        }
        for mode, rs in groups.items()
    }
