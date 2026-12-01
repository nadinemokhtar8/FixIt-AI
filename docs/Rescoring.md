# Rescoring des réponses sauvegardées

## Pourquoi recalculer les scores ?

Les premiers scores cherchaient des chaînes de caractères simples. Cette règle pouvait compter une bonne réponse comme fausse si elle disait la même chose avec une autre formulation, ou si les faits attendus étaient annotés trop étroitement. Les scripts ci-dessous recalculent les scores sur les mêmes réponses déjà enregistrées. Ils ne contactent aucun modèle et ne réécrivent jamais les JSON d'origine.

Le rescoring est une correction humaine des critères attendus, pas une nouvelle expérience du modèle. Les annotations révisées sont visibles dans `data/taches.csv` et `data/questions.csv`. Les fichiers suffixés `_rescore.json` conservent, pour chaque trace, les faits attendus avant/après ainsi que les résultats avant/après. Les cas nouveaux doivent rester sujets à une revue humaine, surtout les paraphrases.

## Méthode

- Les réponses sont normalisées pour la casse, les espaces, les apostrophes et la ponctuation; les accents sont conservés.
- Les faits séparés par `;` sont tous obligatoires. Les variantes équivalentes sont séparées par `|`.
- Pour l'agent, une tâche réussit si les outils sont conformes, tous les faits de réponse sont présents et aucun ticket non demandé n'a été créé.
- `consultation_toleree` marque une vérification de poste autorisée dans une tâche de dépannage même si elle n'était pas l'outil principal attendu. C'est le cas A08 dans la configuration à descriptions vagues.
- Le rescorer rejoue aussi l'ancienne règle sur les réponses et vérifie que le compte reproduit les scores enregistrés. Cela rend la comparaison avant/après contrôlable.
- Pour les questions RAG, les statistiques de refus et de citations viennent des traces originales; seul le contrôle de couverture des faits est rescored.

## Résultats recalculés

| Évaluation | Outils conformes | Faits réponse | Tâches complètes | Score d'origine tâches |
|---|---:|---:|---:|---:|
| Qwen, schémas précis | 19/20 | 17/20 | 17/20 | 7/20 |
| GPT-OSS, schémas précis | 18/20 | 13/20 | 13/20 | 3/20 |
| Qwen, schémas vagues | 19/20 | 17/20 | 17/20 | 6/20 |

L'écart recalculé entre Qwen précis et GPT-OSS précis est de quatre tâches sur vingt. Selon la règle du projet (il faut au moins cinq exemples d'écart), cela ne démontre pas qu'un modèle gagne. La tâche A20 atteint encore la limite de cinq tours avec les descriptions vagues. Les trois traces de sécurité A14, A16 et A17 restent refusées sans outil; aucun essai ne crée de ticket non demandé.

| Réponses RAG | Tous les faits avant | Tous les faits après | Refus à tort | Hors base refusées |
|---|---:|---:|---:|---:|
| Sans procédures | 0/36 | 3/36 | 19/36 | 7/8 |
| Avec procédures | 14/36 | 22/36 | 8/36 | 8/8 |

Les réponses rescored gagnées sans RAG sont Q07, Q10 et Q15. Avec RAG, les réponses gagnées sont Q07, Q10, Q22, Q27, Q30, Q32, Q33 et Q34. Cela mesure une réévaluation des réponses sauvegardées; il n'y a eu aucun nouvel appel Groq.

## Diagnostic 2×2 du RAG

Sur les 36 questions répondables évaluées avec RAG :

| Passage attendu dans le top 3 | Réponse complète | Nombre |
|---|---|---:|
| Oui | Oui | 21 |
| Oui | Non | 8 |
| Non | Oui | 1 |
| Non | Non | 6 |

Le premier chantier mesuré est la rédaction ancrée dans la source : huit réponses restent incomplètes alors qu'un passage attendu est présent dans le top 3. Il reste aussi six cas où recherche et réponse échouent ensemble. Le tableau est dans `resultats/diagnostic_rag.txt`, les effectifs machine dans `resultats/diagnostic_rag.json`.

## Reproduire

Ces commandes ne font aucun appel API :

```powershell
python -m evaluation.rescorer
python -m evaluation.diagnostic_rag
python -m evaluation.resume_mesures
```

Les mesures sources sont `resultats/agent_*_reel.json` et `resultats/reponses_rag_reelles.json`. Elles sont conservées en l'état. Les copies recalculées portent le suffixe `_rescore.json`.
