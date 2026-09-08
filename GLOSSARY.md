# Glossary / Glossaire

Reference terminology for both versions of the documentation. Add a term here before using it in
either language. / Terminologie de référence des deux versions. Ajouter un terme ici avant de
l'utiliser dans l'une ou l'autre langue.

| EN | FR | Definition (EN) | Définition (FR) |
|---|---|---|---|
| agent | agent | An LLM system that takes actions (tool calls, retrieval) to complete a task. | Système à base de LLM qui agit (appels d'outils, recherche) pour accomplir une tâche. |
| annotation queue | file d'annotation | Traces sent to humans for labelling, prioritised and capped per day. | Traces envoyées à des humains pour labellisation, priorisées et plafonnées par jour. |
| capability eval | éval de capacité | An eval that measures what the agent can do; pass rate starts low. | Éval qui mesure ce que l'agent sait faire ; taux de réussite bas au départ. |
| citation guardrail | garde-fou de citation | Deterministic check that an answer anchors at least one context passage. | Contrôle déterministe qu'une réponse ancre au moins un passage du contexte. |
| Cohen's kappa | kappa de Cohen | Agreement between two raters corrected for chance agreement. | Accord entre deux annotateurs corrigé de l'accord dû au hasard. |
| drift | dérive | A change over time in inputs, retrieval or output quality. | Évolution dans le temps des entrées, du retrieval ou de la qualité des sorties. |
| exit code | code de sortie | Process status: 0 pass, 1 below threshold, 2 invalid evaluator, 3 judge error. | Statut du processus : 0 réussi, 1 sous le seuil, 2 évaluateur invalide, 3 erreur du juge. |
| faithfulness | fidélité | The answer is fully supported by the retrieved context. Synonym: groundedness. | La réponse est entièrement supportée par le contexte récupéré. Synonyme : ancrage. |
| gate | gate (de release) | Automated check that blocks a release below a threshold. | Contrôle automatique qui bloque une release sous un seuil. |
| GDS | GDS | Graceful Degradation Score: weighted share of subtasks completed. | Graceful Degradation Score : part pondérée des sous-tâches réussies. |
| golden set | golden set | Frozen, labelled cases used as the reference for offline evaluation. | Jeu de cas figés et labellisés, référence de l'évaluation offline. |
| grader | évaluateur | Logic that scores one aspect of a trial (code, model or human). | Logique qui note un aspect d'un essai (code, modèle ou humain). |
| ground truth | vérité terrain | The correct answer or label, known independently of the system. | Réponse ou label correct, connu indépendamment du système. |
| guardrail | garde-fou | Inline runtime check that blocks or flags an output. | Contrôle en ligne, à l'exécution, qui bloque ou signale une sortie. |
| input drift | dérive des entrées | Change in the distribution of user queries, measured on embeddings. | Évolution de la distribution des requêtes, mesurée sur les embeddings. |
| lagging indicator | indicateur retardé | A signal that moves after the problem has started (here: faithfulness). | Signal qui bouge après le début du problème (ici : la fidélité). |
| leading indicator | indicateur avancé | A signal that moves before quality drops (here: input and retrieval drift). | Signal qui bouge avant la baisse de qualité (ici : dérive des entrées et du retrieval). |
| LLM-as-judge | juge LLM | An LLM prompted with a rubric to grade another model's output. | LLM guidé par une rubrique pour noter la sortie d'un autre modèle. |
| MOP | MOP | Meltdown Onset Point: first step where tool-usage entropy exceeds a threshold while rising. | Meltdown Onset Point : première étape où l'entropie des outils dépasse un seuil en hausse. |
| outcome | résultat | Final state of the environment at the end of a trial. | État final de l'environnement à la fin d'un essai. |
| out-of-distribution rate | taux hors distribution | Share of queries farther from calibration data than its 99th percentile. | Part des requêtes plus éloignées des données de calibration que leur 99e percentile. |
| pass@k | pass@k | Probability that at least one of k trials succeeds. | Probabilité qu'au moins un essai sur k réussisse. |
| pass^k | pass^k | Probability that all k trials succeed. | Probabilité que les k essais réussissent tous. |
| positive case | cas positif | Golden case whose answer is expected to be grounded (label 1). | Cas du golden set dont la réponse est attendue fondée (label 1). |
| precision | précision | Share of flagged answers that are real problems. | Part des réponses signalées qui sont de vrais problèmes. |
| PSI | PSI | Population Stability Index: divergence between two binned distributions. | Population Stability Index : divergence entre deux distributions discrétisées. |
| RDC | RDC | Reliability Decay Curve: mean pass^k per task-duration bucket. | Reliability Decay Curve : pass^k moyen par tranche de durée de tâche. |
| recall | rappel | Share of real problems the evaluator catches. | Part des vrais problèmes que l'évaluateur détecte. |
| reference-free | sans référence | Computable without ground truth (e.g. answer vs context). | Calculable sans vérité terrain (par exemple réponse contre contexte). |
| regression eval | éval de régression | An eval that checks nothing broke; pass rate near 100%. | Éval qui vérifie que rien n'a cassé ; taux de réussite proche de 100 %. |
| replay mode | mode replay | Judge mode that only reads cached verdicts and never calls the API. | Mode du juge qui ne lit que le cache et n'appelle jamais l'API. |
| rolling window | fenêtre glissante | The last N days over which a metric is aggregated. | Les N derniers jours sur lesquels une métrique est agrégée. |
| rubric | rubrique | The grading instructions given to the judge. | Les consignes de notation données au juge. |
| sampling rate | taux d'échantillonnage | Share of production traces sent to the online judge. | Part des traces de production envoyées au juge en ligne. |
| stability | stabilité | Whether the judge gives the same verdict on repeated live calls. | Le juge rend-il le même verdict sur des appels répétés ? |
| task | tâche | A single test with defined inputs and success criteria. | Un test unique, avec entrées et critères de succès définis. |
| trace | trace | Complete record of one agent interaction. Synonym: transcript. | Enregistrement complet d'une interaction de l'agent. Synonyme : transcription. |
| trap | piège | Plausible but unsupported answer, used to check the judge can say no. | Réponse plausible mais non fondée, qui vérifie que le juge sait dire non. |
| trial | essai | One attempt at a task. | Une tentative sur une tâche. |
| VAF | VAF | Variance Amplification Factor: variance of pass@1 on long vs short tasks. | Variance Amplification Factor : variance du pass@1 sur tâches longues contre courtes. |
| verdict cache | cache de verdicts | Versioned store of judge verdicts keyed by rubric version and inputs. | Stockage versionné des verdicts, indexé par version de rubrique et entrées. |
| Wilson interval | intervalle de Wilson | Confidence interval for a proportion, reliable near 0 and 1. | Intervalle de confiance d'une proportion, fiable près de 0 et 1. |
