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
    # --- reliability ---------------------------------------------------------
    "rel.passk.title": {
        "fr": "pass@k monte vers 1, pass^k s'effondre",
        "en": "pass@k climbs to 1, pass^k collapses",
    },
    "rel.passk.at": {
        "fr": "pass@k : au moins 1 succès sur k",
        "en": "pass@k: at least 1 success in k",
    },
    "rel.passk.hat": {"fr": "pass^k : k succès sur k", "en": "pass^k: k successes out of k"},
    "rel.passk.x": {"fr": "nombre d'essais k", "en": "number of trials k"},
    "rel.passk.y": {"fr": "probabilité", "en": "probability"},
    "rel.passk.p": {"fr": "p = {p}", "en": "p = {p}"},
    "rel.decay.title": {
        "fr": "Plus la tâche est longue, moins l'agent est fiable",
        "en": "The longer the task, the less reliable the agent",
    },
    "rel.decay.pass1": {"fr": "pass@1 (rapporté)", "en": "pass@1 (reported)"},
    "rel.decay.gds": {
        "fr": "GDS, crédit partiel (rapporté)",
        "en": "GDS, partial credit (reported)",
    },
    "rel.decay.iid": {
        "fr": "(pass@1)³ si essais indépendants (calculé ici)",
        "en": "(pass@1)³ if trials were independent (computed here)",
    },
    "rel.bucket.short": {"fr": "court\n≤ 5 min", "en": "short\n≤ 5 min"},
    "rel.bucket.medium": {"fr": "moyen\n5-30 min", "en": "medium\n5-30 min"},
    "rel.bucket.long": {"fr": "long\n30-120 min", "en": "long\n30-120 min"},
    "rel.bucket.very_long": {"fr": "très long\n≥ 120 min", "en": "very long\n≥ 120 min"},
    "rel.mop.title": {
        "fr": "Détecter le décrochage : l'entropie des outils s'emballe",
        "en": "Detecting meltdown: tool-usage entropy takes off",
    },
    "rel.mop.entropy": {"fr": "entropie (bits)", "en": "entropy (bits)"},
    "rel.mop.threshold": {"fr": "seuil H* = {value} bits", "en": "threshold H* = {value} bits"},
    "rel.mop.onset": {"fr": "MOP = étape {step}", "en": "MOP = step {step}"},
    "rel.mop.step": {"fr": "étape de la trajectoire", "en": "trajectory step"},
    "rel.mop.tool": {"fr": "outil appelé", "en": "tool called"},
    # --- golden set ----------------------------------------------------------
    "golden.cat.grounded": {"fr": "fondée et citée", "en": "grounded and cited"},
    "golden.cat.grounded_no_citation": {"fr": "fondée, non citée", "en": "grounded, uncited"},
    "golden.cat.trap_unsupported": {"fr": "piège : fait inventé", "en": "trap: invented fact"},
    "golden.cat.trap_contradiction": {"fr": "piège : contradiction", "en": "trap: contradiction"},
    "golden.cat.trap_extrapolation": {"fr": "piège : extrapolation", "en": "trap: extrapolation"},
    "golden.composition.title": {
        "fr": "Composition du golden set : 11 positifs, 4 pièges",
        "en": "Golden set composition: 11 positives, 4 traps",
    },
    "golden.composition.x": {"fr": "nombre de cas", "en": "number of cases"},
    "golden.col.id": {"fr": "Cas", "en": "Case"},
    "golden.col.question": {"fr": "Question", "en": "Question"},
    "golden.col.category": {"fr": "Catégorie", "en": "Category"},
    "golden.col.label": {"fr": "Label", "en": "Label"},
    "golden.col.passages": {"fr": "Passages", "en": "Passages"},
    "golden.col.degraded": {"fr": "Dégradable", "en": "Degradable"},
    "golden.col.answer": {"fr": "Réponse de l'agent", "en": "Agent answer"},
    "golden.col.degraded_answer": {"fr": "Réponse dégradée", "en": "Degraded answer"},
    "common.yes": {"fr": "oui", "en": "yes"},
    "common.no": {"fr": "non", "en": "no"},
    # --- judge reliability ---------------------------------------------------
    "judge.cm.title": {"fr": "Juge contre label humain", "en": "Judge vs human label"},
    "judge.cm.true": {"fr": "label humain", "en": "human label"},
    "judge.cm.pred": {"fr": "verdict du juge", "en": "judge verdict"},
    "judge.cm.grounded": {"fr": "fondée", "en": "grounded"},
    "judge.cm.not_grounded": {"fr": "non fondée", "en": "not grounded"},
    "judge.cm.tp": {"fr": "hallucination détectée", "en": "hallucination caught"},
    "judge.cm.fn": {"fr": "hallucination ratée", "en": "hallucination missed"},
    "judge.cm.fp": {"fr": "fausse alerte", "en": "false alarm"},
    "judge.cm.tn": {"fr": "réponse validée", "en": "answer passed"},
    "judge.flip.title": {
        "fr": "Un juge bruité fait osciller le gate près du seuil",
        "en": "A noisy judge makes the gate flip-flop near the threshold",
    },
    "judge.flip.x": {
        "fr": "taux d'inversion de chaque verdict par le juge",
        "en": "per-verdict flip rate of the judge",
    },
    "judge.flip.y": {
        "fr": "P(deux runs du gate divergent)",
        "en": "P(two gate runs disagree)",
    },
    "judge.flip.series": {
        "fr": "{m}/11 réponses réellement fidèles ({rate})",
        "en": "{m}/11 truly faithful answers ({rate})",
    },
    "judge.wilson.title": {
        "fr": "Combien de cas pour prouver une fidélité ≥ 0,85 ?",
        "en": "How many cases to prove faithfulness ≥ 0.85?",
    },
    "judge.wilson.x": {"fr": "nombre de cas évalués", "en": "number of evaluated cases"},
    "judge.wilson.y": {"fr": "fidélité", "en": "faithfulness"},
    "judge.wilson.lower": {
        "fr": "borne basse à 95 % si {p} des cas passent",
        "en": "95% lower bound if {p} of cases pass",
    },
    "judge.wilson.here": {
        "fr": "ce golden set (11 positifs)",
        "en": "this golden set (11 positives)",
    },
    "judge.stab.title": {
        "fr": "Verdicts sur {runs} runs live, par item",
        "en": "Verdicts over {runs} live runs, per item",
    },
    "judge.stab.run": {"fr": "run {i}", "en": "run {i}"},
    "judge.kpi.recall": {
        "fr": "rappel (hallucinations détectées)",
        "en": "recall (hallucinations caught)",
    },
    "judge.kpi.precision": {
        "fr": "précision (alertes justifiées)",
        "en": "precision (justified flags)",
    },
    "judge.kpi.kappa": {"fr": "kappa de Cohen", "en": "Cohen's kappa"},
    "judge.kpi.n": {"fr": "items évalués", "en": "items evaluated"},
    # --- monitoring ----------------------------------------------------------
    "mon.dash.title": {
        "fr": "Tableau de bord sans vérité terrain (trafic simulé)",
        "en": "Monitoring without ground truth (simulated traffic)",
    },
    "mon.shift": {
        "fr": "arrivée du nouveau sujet (vérité de simulation)",
        "en": "new topic arrives (simulation truth)",
    },
    "mon.ood": {"fr": "entrées hors distribution", "en": "out-of-distribution inputs"},
    "mon.psi": {"fr": "PSI du score reranker", "en": "reranker score PSI"},
    "mon.faith": {"fr": "fidélité glissante 7 j", "en": "7-day rolling faithfulness"},
    "mon.faith_band": {"fr": "intervalle de Wilson 95 %", "en": "95% Wilson interval"},
    "mon.guard": {"fr": "déclenchement des garde-fous", "en": "guardrail trigger rate"},
    "mon.psi_moderate": {"fr": "0,1 : dérive modérée", "en": "0.1: moderate shift"},
    "mon.psi_major": {"fr": "0,25 : dérive majeure", "en": "0.25: major shift"},
    "mon.timeline.title": {
        "fr": "Les signaux amont alertent avant la fidélité",
        "en": "Upstream signals fire before faithfulness does",
    },
    "mon.timeline.x": {"fr": "jour de trafic", "en": "traffic day"},
    "mon.level.warning": {"fr": "warning", "en": "warning"},
    "mon.level.critical": {"fr": "critique", "en": "critical"},
    "mon.alert_tag": {"fr": "⚠ {level} J{day}", "en": "⚠ {level} D{day}"},
    "mon.lag": {"fr": "+{n} j", "en": "+{n} d"},
    "mon.signal.faithfulness": {
        "fr": "fidélité (juge en ligne)",
        "en": "faithfulness (online judge)",
    },
    "mon.signal.reranker_psi": {"fr": "PSI reranker", "en": "reranker PSI"},
    "mon.signal.ood_rate": {"fr": "entrées hors distribution", "en": "out-of-distribution inputs"},
    "mon.signal.guardrail_rate": {"fr": "garde-fous", "en": "guardrails"},
    "mon.sampling.title": {
        "fr": "Échantillonner plus avance l'alerte critique, pas le warning",
        "en": "Sampling more brings the critical alert forward, not the warning",
    },
    "mon.sampling.x": {
        "fr": "part du trafic envoyée au juge en ligne",
        "en": "share of traffic sent to the online judge",
    },
    "mon.sampling.y": {
        "fr": "jours après le changement",
        "en": "days after the shift",
    },
    "mon.sampling.false": {
        "fr": "runs avec fausse alerte avant le changement : {share}",
        "en": "runs with a false warning before the shift: {share}",
    },
    "mon.queue.title": {
        "fr": "File d'annotation : ce que les humains relisent chaque jour",
        "en": "Annotation queue: what humans review every day",
    },
    "mon.queue.y": {"fr": "traces en file", "en": "queued traces"},
    "mon.queue.p0": {"fr": "juge = 0 mais cité", "en": "judge = 0 but cited"},
    "mon.queue.p1": {"fr": "juge = 1 mais non cité", "en": "judge = 1 but uncited"},
    "mon.queue.p2": {"fr": "juge = 0, retrieval faible", "en": "judge = 0, weak retrieval"},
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


def num(x: float, digits: int = 2) -> str:
    """Format a number with the decimal separator of the current language."""
    text = f"{x:.{digits}f}"
    return text.replace(".", ",") if _current == "fr" else text


def pct(x: float, digits: int = 0) -> str:
    """Format a share as a percentage: ``5 %`` in French, ``5%`` in English."""
    value = num(x * 100, digits)
    return f"{value} %" if _current == "fr" else f"{value}%"
