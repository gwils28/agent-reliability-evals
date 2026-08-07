"""Label dictionary for every user-facing string (chart titles, legends, messages).

Code stays in English; what a reader sees comes from here, in the language set by
:func:`set_lang`. A label missing in one language is a test failure, not a
fallback.

Usage::

    from agent_evals.i18n import set_lang, t
    set_lang("fr")
    ax.set_title(t("harness.degradation.title"))
"""

from __future__ import annotations

LANGS = ("fr", "en")
_current = "en"

LABELS: dict[str, dict[str, str]] = {
    # --- generic -------------------------------------------------------------
    "common.pass": {"fr": "réussi", "en": "pass"},
    "common.fail": {"fr": "échec", "en": "fail"},
    "common.threshold": {"fr": "seuil {value}", "en": "threshold {value}"},
    "common.case": {"fr": "cas", "en": "case"},
    "common.day": {"fr": "jour", "en": "day"},
    "common.rate": {"fr": "taux", "en": "rate"},
    # --- harness ---------------------------------------------------------------
    "harness.matrix.title": {
        "fr": "Verdict par cas et par évaluateur",
        "en": "Verdict per case and per evaluator",
    },
    "harness.matrix.label": {"fr": "Label humain", "en": "Human label"},
    "harness.matrix.judge": {"fr": "Juge LLM", "en": "LLM judge"},
    "harness.matrix.citation": {"fr": "Garde-fou citation", "en": "Citation guardrail"},
    "harness.matrix.grounded": {"fr": "fondée / ancrée", "en": "grounded / anchored"},
    "harness.matrix.not_grounded": {
        "fr": "non fondée / non ancrée",
        "en": "not grounded / not anchored",
    },
    "harness.matrix.trap": {"fr": "piège", "en": "trap"},
    "harness.degradation.title": {
        "fr": "Le gate bascule dès la 2e réponse dégradée",
        "en": "The gate flips at the 2nd degraded answer",
    },
    "harness.degradation.x": {
        "fr": "Nombre de réponses dégradées (sur 11 positifs)",
        "en": "Number of degraded answers (out of 11 positives)",
    },
    "harness.degradation.y": {"fr": "faithfulness_rate", "en": "faithfulness_rate"},
    "harness.degradation.pass_zone": {"fr": "gate réussi (exit 0)", "en": "gate passes (exit 0)"},
    "harness.degradation.fail_zone": {"fr": "gate échoue (exit 1)", "en": "gate fails (exit 1)"},
    "harness.coverage.title": {
        "fr": "Chaque évaluateur attrape un mode d'échec différent",
        "en": "Each evaluator catches a different failure mode",
    },
    "harness.coverage.y": {"fr": "cas signalés", "en": "cases flagged"},
    "harness.coverage.traps": {"fr": "Pièges (non fondés)", "en": "Traps (unsupported)"},
    "harness.coverage.uncited": {"fr": "Fidèles mais non cités", "en": "Faithful but uncited"},
    "harness.coverage.degraded": {"fr": "Réponses dégradées", "en": "Degraded answers"},
    "harness.summary.title": {"fr": "Métriques agrégées du run", "en": "Aggregate run metrics"},
    "harness.metric.faithfulness_rate": {"fr": "faithfulness_rate", "en": "faithfulness_rate"},
    "harness.metric.citation_pass_rate": {"fr": "citation_pass_rate", "en": "citation_pass_rate"},
    "harness.metric.trap_detection_rate": {
        "fr": "trap_detection_rate",
        "en": "trap_detection_rate",
    },
    "harness.metric.case_pass_rate": {"fr": "case_pass_rate", "en": "case_pass_rate"},
}


def set_lang(lang: str) -> None:
    """Select the language of every label returned by :func:`t`."""
    global _current
    if lang not in LANGS:
        raise ValueError(f"unsupported language {lang!r}, expected one of {LANGS}")
    _current = lang


def get_lang() -> str:
    return _current


def t(key: str, **fmt) -> str:
    """Translate ``key`` into the current language, formatting ``{placeholders}``."""
    try:
        text = LABELS[key][_current]
    except KeyError as exc:
        raise KeyError(f"missing label {key!r} for language {_current!r}") from exc
    return text.format(**fmt) if fmt else text
