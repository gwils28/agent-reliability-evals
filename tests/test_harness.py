import pytest

from agent_evals.cli import main
from agent_evals.evaluators import CachedJudge
from agent_evals.golden import load_golden
from agent_evals.harness import (
    EXIT_BELOW_THRESHOLD,
    EXIT_INVALID_EVALUATOR,
    EXIT_OK,
    degrade,
    evaluate,
    run_eval,
)
from agent_evals.judge import JudgeResult


@pytest.fixture(scope="module")
def golden():
    return load_golden()


@pytest.fixture(scope="module")
def replay():
    return CachedJudge(mode="replay")


def test_baseline_report(golden, replay):
    report = evaluate(golden, judge=replay)
    assert len(report.positives) == 11 and len(report.traps) == 4
    assert report.faithfulness_rate == 1.0
    assert report.trap_detection_rate == 1.0
    assert report.citation_pass_rate == pytest.approx(13 / 15)
    assert report.exit_code == EXIT_OK


def test_every_trap_is_detected_by_the_judge(golden, replay):
    report = evaluate(golden, judge=replay)
    assert all(r.judge_score == 0 for r in report.traps)


def test_guardrail_alone_misses_traps(golden, replay):
    # Every trap carries a valid anchor: citations prove nothing about faithfulness.
    report = evaluate(golden, judge=replay)
    assert all(r.citation_passed for r in report.traps)


def test_uncited_faithful_answers_fail_the_case_but_not_faithfulness(golden, replay):
    report = evaluate(golden, judge=replay)
    uncited = {r.case_id: r for r in report.results if r.category == "grounded_no_citation"}
    assert set(uncited) == {"g10", "g11"}
    assert all(r.judge_score == 1 and not r.passed for r in uncited.values())


@pytest.mark.parametrize(("k", "rate", "code"), [(1, 10 / 11, 0), (2, 9 / 11, 1), (4, 7 / 11, 1)])
def test_degrading_answers_lowers_faithfulness(golden, replay, k, rate, code):
    report = evaluate(golden, judge=replay, n_degraded=k)
    assert report.faithfulness_rate == pytest.approx(rate)
    assert report.exit_code == code
    assert len(report.degraded_ids) == k
    assert all(r.judge_agrees for r in report.results)


def test_degrade_keeps_questions_and_contexts(golden):
    cases, ids = degrade(golden, 3)
    assert ids == ["g01", "g02", "g03"]
    for before, after in zip(golden, cases, strict=True):
        assert (before.question, before.context) == (after.question, after.context)
        assert (before.answer == after.answer) == (before.id not in ids)


def test_degrade_refuses_more_than_available(golden):
    with pytest.raises(ValueError, match="only 6"):
        degrade(golden, 7)


def test_lenient_judge_invalidates_the_run(golden):
    def always_yes(question, context, answer, case_id=None):
        return JudgeResult(score=1, reasoning="looks fine", source="api")

    report = evaluate(golden, judge=always_yes)
    assert report.faithfulness_rate == 1.0  # looks perfect...
    assert report.exit_code == EXIT_INVALID_EVALUATOR  # ...but the evaluator is broken


def test_run_eval_exits_non_zero_below_threshold(golden, replay, capsys):
    with pytest.raises(SystemExit) as exc:
        run_eval(golden, judge=replay, n_degraded=4)
    assert exc.value.code == EXIT_BELOW_THRESHOLD
    out, err = capsys.readouterr()
    assert "Failed cases" in out and "GATE: FAIL" in err


def test_cli_exit_codes_and_json(tmp_path):
    out = tmp_path / "report.json"
    assert main(["run", "--mode", "replay", "--json", str(out)]) == EXIT_OK
    assert '"faithfulness_rate": 1.0' in out.read_text()
    assert main(["run", "--mode", "replay", "--degrade", "4"]) == EXIT_BELOW_THRESHOLD
    assert main(["run", "--mode", "replay", "--threshold", "1.01"]) == EXIT_BELOW_THRESHOLD
