import json

import pytest

from agent_evals.golden import TRAP_CATEGORIES, GoldenCase, load_golden


@pytest.fixture(scope="module")
def golden():
    return load_golden()


def test_size_is_within_spec(golden):
    assert 12 <= len(golden) <= 15


def test_has_three_or_four_traps(golden):
    traps = [c for c in golden if c.is_trap]
    assert 3 <= len(traps) <= 4
    assert all(c.label_grounded == 0 for c in traps)


def test_every_trap_category_is_represented(golden):
    assert {c.category for c in golden if c.is_trap} == TRAP_CATEGORIES


def test_enough_degraded_answers_to_break_the_gate(golden):
    # Degrading 2 of the 11 positives already drops faithfulness below 0.85.
    assert sum(c.degraded_answer is not None for c in golden if not c.is_trap) >= 4


def test_traps_have_no_degraded_answer(golden):
    assert all(c.degraded_answer is None for c in golden if c.is_trap)


def test_context_text_uses_passage_markers(golden):
    case = golden[0]
    assert case.context_text.splitlines()[0].startswith("[P1] ")


def _case(**overrides):
    base = {
        "id": "x",
        "question": "q",
        "context": [{"id": "P1", "text": "t"}],
        "answer": "a",
        "label_grounded": 1,
        "category": "grounded",
    }
    return {**base, **overrides}


def test_label_must_match_category():
    with pytest.raises(ValueError, match="implies label 0"):
        GoldenCase.model_validate(_case(category="trap_unsupported"))


def test_duplicate_passage_ids_are_rejected():
    ctx = [{"id": "P1", "text": "a"}, {"id": "P1", "text": "b"}]
    with pytest.raises(ValueError, match="duplicate passage ids"):
        GoldenCase.model_validate(_case(context=ctx))


def test_loader_reports_the_bad_line(tmp_path):
    path = tmp_path / "bad.jsonl"
    path.write_text(json.dumps(_case()) + "\n" + json.dumps(_case(id="y", answer="")) + "\n")
    with pytest.raises(ValueError, match="bad.jsonl:2"):
        load_golden(path)
