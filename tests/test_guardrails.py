import pytest

from agent_evals.guardrails import check_citations, guardrail_has_citation

CONTEXT = (
    "[P1] Standard workspaces are limited to 600 API requests per minute per workspace.\n"
    "[P2] Enterprise workspaces can request a custom limit through their account manager."
)


@pytest.mark.parametrize(
    "answer",
    [
        "The limit is 600 requests per minute [P1].",
        "Ask your account manager [P2].",
        "Both apply [P1][P2].",
        "Both apply [P1, P2].",
        'The docs say "limited to 600 API requests per minute".',
        "The docs say “request a custom limit through their account manager”.",
    ],
)
def test_anchored_answers_pass(answer):
    assert guardrail_has_citation(answer, CONTEXT)


@pytest.mark.parametrize(
    "answer",
    [
        "The limit is 600 requests per minute.",  # faithful but anchors nothing
        'They say "600 requests".',  # quote too short to be an anchor
        'They say "limited to 900 API requests per minute".',  # quote not in the context
        "",
    ],
)
def test_unanchored_answers_fail(answer):
    assert not guardrail_has_citation(answer, CONTEXT)


def test_quote_matching_ignores_case_and_spacing():
    assert guardrail_has_citation('"Limited  to 600 API\nrequests"', CONTEXT)


def test_result_explains_itself():
    result = check_citations("600 per minute [P1].", CONTEXT)
    assert result.passed
    assert result.markers == ("P1",)
    assert "P1" in result.reason


def test_is_deterministic():
    answer = "Both apply [P1][P2]."
    assert len({check_citations(answer, CONTEXT) for _ in range(20)}) == 1


def test_citation_to_unknown_passage_fails():
    result = check_citations("The limit is 600 [P1][P7].", CONTEXT)
    assert not result.passed
    assert result.unknown_markers == ("P7",)
    assert "P7" in result.reason


def test_only_unknown_markers_fail():
    assert not guardrail_has_citation("Per the docs [P3].", CONTEXT)
