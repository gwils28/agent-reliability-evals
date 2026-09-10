import matplotlib.pyplot as plt
import pytest

from agent_evals import i18n, plots
from agent_evals.evaluators import CachedJudge
from agent_evals.golden import load_golden
from agent_evals.harness import degradation_points, evaluate, evaluator_coverage


@pytest.fixture(autouse=True)
def restore_lang():
    yield
    i18n.set_lang("en")


@pytest.mark.parametrize("key", sorted(i18n.LABELS))
def test_every_label_exists_in_every_language(key):
    entry = i18n.LABELS[key]
    assert set(entry) == set(i18n.LANGS), key
    assert all(entry[lang].strip() for lang in i18n.LANGS), key


def test_placeholders_match_across_languages():
    import string

    fields = string.Formatter()
    for key, entry in i18n.LABELS.items():
        names = [{f for _, f, _, _ in fields.parse(entry[lang]) if f} for lang in i18n.LANGS]
        assert names[0] == names[1], key


def test_set_lang_switches_and_validates():
    i18n.set_lang("fr")
    assert i18n.t("common.fail") == "échec"
    i18n.set_lang("en")
    assert i18n.t("common.threshold", value=0.85) == "threshold 0.85"
    with pytest.raises(ValueError):
        i18n.set_lang("de")


def test_missing_label_is_an_error():
    with pytest.raises(KeyError, match="missing label"):
        i18n.t("does.not.exist")


@pytest.mark.parametrize("lang", i18n.LANGS)
def test_harness_figures_render_in_both_languages(lang):
    i18n.set_lang(lang)
    golden, judge = load_golden(), CachedJudge(mode="replay")
    figures = [
        plots.plot_case_matrix(evaluate(golden, judge=judge)),
        plots.plot_degradation_curve(degradation_points(golden, judge)),
        plots.plot_evaluator_coverage(evaluator_coverage(golden, judge)),
    ]
    assert all(fig.axes[0].get_title(loc="left") for fig in figures)
    plt.close("all")


def test_numbers_follow_the_language():
    i18n.set_lang("fr")
    assert i18n.num(0.85) == "0,85" and i18n.pct(0.05) == "5 %"
    i18n.set_lang("en")
    assert i18n.num(0.85) == "0.85" and i18n.pct(0.05) == "5%"
