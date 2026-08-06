"""The release gate, as a test: `make test` fails when faithfulness drops below 0.85.

Runs in replay mode, so it needs no API key and costs nothing. After a rubric or
model change, refresh the cache with `agent-evals run --mode live` first.
"""

from agent_evals.evaluators import CachedJudge
from agent_evals.golden import load_golden
from agent_evals.harness import evaluate

THRESHOLD = 0.85


def test_faithfulness_gate():
    report = evaluate(load_golden(), judge=CachedJudge(mode="replay"), threshold=THRESHOLD)
    assert report.trap_detection_rate == 1.0, "judge let a trap through: evaluator invalid"
    assert report.faithfulness_rate >= THRESHOLD, (
        f"faithfulness_rate {report.faithfulness_rate:.3f} < {THRESHOLD}"
    )
