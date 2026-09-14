# agent-reliability-evals

*[English version](README.md)*

[![CI](https://github.com/gwils28/agent-reliability-evals/actions/workflows/ci.yml/badge.svg)](https://github.com/gwils28/agent-reliability-evals/actions/workflows/ci.yml)
[![Docs](https://github.com/gwils28/agent-reliability-evals/actions/workflows/docs.yml/badge.svg)](https://gwils28.github.io/agent-reliability-evals/fr/)

Comment rendre un agent LLM **fiable de façon prouvée** : un harness d'évaluation offline qui bloque
une release comme un test unitaire, un juge LLM auditable, un garde-fou déterministe, et une
surveillance de dérive sans vérité terrain pour la production. Le tout documenté dans un site
bilingue dont les figures sont recalculées à partir du code.

**Documentation : <https://gwils28.github.io/agent-reliability-evals/fr/>**

## Contenu

| Brique | Rôle | Code |
|---|---|---|
| Golden set | 15 cas RAG labellisés : 11 positifs, 4 pièges (réponses plausibles mais non fondées), 6 réponses dégradées | `data/golden/`, `golden.py` |
| Garde-fou de citation | Déterministe : la réponse ancre-t-elle au moins un passage ? 0 appel LLM | `guardrails.py` |
| Juge LLM | Rubrique binaire de fidélité, sortie structurée, raisonnement conservé, cache versionné | `judge_prompt.py`, `judge.py`, `cache.py` |
| Harness et gate | `faithfulness_rate`, `citation_pass_rate`, `trap_detection_rate` ; code de sortie non nul sous 0,85 | `harness.py`, `cli.py`, `tests/test_eval_gate.py` |
| Fiabilité du juge | Matrice de confusion, kappa de Cohen, intervalles de Wilson, protocole de stabilité sur 3 runs | `metrics.py`, `stability.py` |
| Science de la fiabilité | `pass@k`, `pass^k`, RDC, VAF, GDS, point de décrochage (Khanal et al., 2026) | `reliability.py` |
| Surveillance de dérive | Trafic de production simulé, dérive des entrées, PSI du reranker, fidélité glissante, alertes, file d'annotation, trace vers éval | `monitoring.py` |

## Démarrage rapide

```bash
make install          # uv sync
make eval             # harness sur le golden set             -> exit 0
make eval-degraded    # 4 réponses dégradées                   -> exit 1
make test             # tests unitaires + gate en pytest
make docs             # site Quarto bilingue dans _site/
```

Codes de sortie : `0` réussi, `1` fidélité sous le seuil (l'agent a régressé), `2` un piège a été
jugé fondé (l'évaluateur est invalide), `3` le juge n'a pas pu tourner.

## Lancer le juge en direct

Le juge appelle l'API Anthropic (`claude-opus-5-5` par défaut, modifiable avec
`AGENT_EVALS_JUDGE_MODEL`). Les modèles Claude actuels n'acceptent plus `temperature` : la
reproductibilité vient de la sortie structurée, du cache versionné et d'un protocole qui mesure la
stabilité sur plusieurs runs.

```bash
# ANTHROPIC_API_KEY=... dans .env (ignoré par git), ou : ant auth login
uv run --env-file .env agent-evals run --mode live                 # rejuge tous les cas, rafraîchit le cache
uv run --env-file .env agent-evals run --degrade 6 --mode live  # idem pour les réponses dégradées
uv run --env-file .env agent-evals stability --runs 3  # 63 appels, écrit reports/stability.json
```

> **Provenance des verdicts versionnés.** Les 21 verdicts de `data/judge_cache/` ont été produits
> par `claude-opus-5-5` (`source: api`) le 14/09/2026. Ils concordent avec les labels humains sur tous
> les items, et le protocole de stabilité sur 3 runs n'a trouvé aucun item instable
> (`reports/stability.json`). Les 21 anciens enregistrements `seed` rédigés à la main restent dans le
> fichier pour l'historique ; le dernier enregistrement d'une clé l'emporte.

## Organisation du dépôt

```text
src/agent_evals/     package (code, docstrings et tests en anglais)
data/golden/         golden set (JSONL)
data/judge_cache/    verdicts du juge versionnés
tests/               tests unitaires et gate d'évaluation
src/fr/, src/en/     sources de la documentation (Quarto), mêmes noms de fichiers
src/shared/          ressources copiées dans chaque projet au build
scripts/             contrôle de parité FR/EN
GLOSSARY.md          terminologie FR/EN
SPEC.md              cadrage ; IMPLEMENTATION_NOTES.md : écarts et décisions
```

## Licence

MIT, voir [LICENSE](LICENSE).
