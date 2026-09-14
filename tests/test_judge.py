from types import SimpleNamespace

import pytest

from agent_evals.cache import VerdictCache, cache_key
from agent_evals.evaluators import CachedJudge, CacheMissError, judge_groundedness
from agent_evals.golden import load_golden
from agent_evals.judge import AnthropicJudge, JudgeError, JudgeResult
from agent_evals.judge_prompt import SYSTEM_PROMPT, Verdict, render_user_prompt


class FakeBackend:
    """Stands in for the API: counts calls and returns a fixed verdict."""

    def __init__(self, score=1):
        self.calls = 0
        self.score = score

    def __call__(self, question, context, answer):
        self.calls += 1
        return JudgeResult(score=self.score, reasoning="fake", model="fake-model", source="api")


def fake_client(stop_reason="end_turn", parsed=None):
    response = SimpleNamespace(
        stop_reason=stop_reason,
        stop_details=None,
        parsed_output=parsed,
        model="claude-opus-5-5",
        usage=SimpleNamespace(input_tokens=10, output_tokens=5),
    )
    calls = []

    def parse(**kwargs):
        calls.append(kwargs)
        return response

    client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(parse=parse)))
    return client, calls


# --- rubric -----------------------------------------------------------------


def test_rubric_is_binary_and_strict():
    assert '"no"' in SYSTEM_PROMPT and "unsure" in SYSTEM_PROMPT
    assert list(Verdict.model_fields) == ["reasoning", "unsupported_claims", "grounded"]
    assert Verdict(reasoning="r", unsupported_claims=[], grounded="yes").score == 1
    assert Verdict(reasoning="r", unsupported_claims=["x"], grounded="no").score == 0


def test_user_prompt_contains_all_inputs():
    prompt = render_user_prompt("Q?", "[P1] ctx", "ans")
    assert "<question>\nQ?" in prompt and "[P1] ctx" in prompt and "<answer>\nans" in prompt


# --- API backend --------------------------------------------------------------


def test_backend_sends_structured_request_without_sampling_params():
    verdict = Verdict(reasoning="ok", unsupported_claims=[], grounded="yes")
    client, calls = fake_client(parsed=verdict)
    result = AnthropicJudge(client=client)("q", "c", "a")
    assert result.score == 1 and result.source == "api"
    sent = calls[0]
    assert sent["output_format"] is Verdict
    assert sent["output_config"] == {"effort": "low"}
    assert sent["fallbacks"] == "default"
    assert "temperature" not in sent


@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens"])
def test_backend_raises_on_unusable_stop_reasons(stop_reason):
    client, _ = fake_client(stop_reason=stop_reason)
    with pytest.raises(JudgeError):
        AnthropicJudge(client=client)("q", "c", "a")


def test_backend_raises_when_nothing_parsed():
    client, _ = fake_client(parsed=None)
    with pytest.raises(JudgeError, match="no parsable verdict"):
        AnthropicJudge(client=client)("q", "c", "a")


# --- cache and modes ---------------------------------------------------------


def test_cache_key_depends_on_every_input_and_the_rubric_version():
    base = cache_key("q", "c", "a")
    assert base == cache_key("q", "c", "a")
    assert len({base, cache_key("q2", "c", "a"), cache_key("q", "c2", "a")}) == 3
    assert base != cache_key("q", "c", "a2")
    assert base != cache_key("q", "c", "a", prompt_version="groundedness-v2")


def test_replay_miss_raises(tmp_path):
    judge = CachedJudge("replay", VerdictCache(tmp_path / "c.jsonl"), FakeBackend())
    with pytest.raises(CacheMissError, match="--mode live"):
        judge("q", "c", "a")


def test_auto_calls_once_then_replays(tmp_path):
    backend = FakeBackend()
    judge = CachedJudge("auto", VerdictCache(tmp_path / "c.jsonl"), backend)
    first, second = judge("q", "c", "a"), judge("q", "c", "a")
    assert backend.calls == 1
    assert (first.source, second.source) == ("api", "cache")
    assert first.score == second.score


def test_live_always_calls_and_persists(tmp_path):
    path = tmp_path / "c.jsonl"
    backend = FakeBackend(score=0)
    judge = CachedJudge("live", VerdictCache(path), backend)
    judge("q", "c", "a")
    judge("q", "c", "a")
    assert backend.calls == 2
    reloaded = VerdictCache(path)
    assert len(reloaded) == 1 and reloaded.get(reloaded.key("q", "c", "a")).score == 0


def test_unknown_mode_is_rejected():
    with pytest.raises(ValueError):
        CachedJudge("sometimes", VerdictCache(), FakeBackend())


def test_judge_groundedness_signature(tmp_path):
    judge = CachedJudge("auto", VerdictCache(tmp_path / "c.jsonl"), FakeBackend())
    assert judge_groundedness("q", "c", "a", judge=judge) == (1, "fake")


# --- committed cache -------------------------------------------------------


def test_committed_cache_covers_every_answer_and_degraded_answer():
    cache = VerdictCache()
    for case in load_golden():
        for text in filter(None, (case.answer, case.degraded_answer)):
            assert cache.key(case.question, case.context_text, text) in cache, case.id


def test_seed_verdicts_are_flagged_as_such():
    records = list(VerdictCache())
    seeds = [r for r in records if r["source"] == "seed"]
    assert all(r["model"] == "seed-manual" for r in seeds)


def test_judge_text_is_normalised_before_storage():
    """Model prose may contain the em dash, which the repository bans in every file."""
    dash = chr(0x2014)
    verdict = Verdict(
        reasoning=f"Claim 1: 30 days {dash} supported by P1.",
        unsupported_claims=[f"kept 90 days {dash} contradicted"],
        grounded="yes",
    )
    result = JudgeResult.from_verdict(verdict, model="m", source="api")
    assert dash not in result.reasoning
    assert result.reasoning == "Claim 1: 30 days - supported by P1."
    assert result.unsupported_claims == ("kept 90 days - contradicted",)


def test_committed_cache_has_no_em_dash():
    from agent_evals.cache import CACHE_DIR

    text = (CACHE_DIR / "groundedness-v1.jsonl").read_text(encoding="utf-8")
    assert chr(0x2014) not in text
