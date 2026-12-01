# FixIT AI — rapport pédagogique (état mesuré)

## 1. Présentation

FixIT AI est un prototype pédagogique d'assistant pour le service informatique fictif Solenis. Il propose six routes HTTP : santé, tri texte, audio, image, question documentaire et agent. Le mode simulé est le mode par défaut. Des mesures Groq réelles ont été exécutées pour la classification texte, la génération RAG et deux configurations Qwen de l'agent. La recherche locale utilise FastEmbed, le cosinus, des passages sourcés et un seuil calibré. L'agent de l'atelier 5 est une boucle LLM à cinq outils; son évaluation montre une faiblesse de rédaction finale.

## 2. Notions de cours

- **Benchmark** : même jeu de cas, mêmes consignes et protocole contrôlé pour comparer des variantes.
- **Accuracy** : part de toutes les réponses correctes. Elle peut masquer une classe rare : si 90 % des cas sont d'une classe, prédire toujours cette classe donne 90 % d'accuracy et zéro rappel pour les autres.
- **Précision** = vrais positifs / prédictions positives ; **rappel** = vrais positifs / cas réellement positifs ; **F1** est leur moyenne harmonique ; **macro-F1** moyenne les F1 de classe sans pondération par effectif.
- **Une variable à la fois** : conserver jeu, parsing et consigne lorsque le modèle change. Sans cela, l'effet observé est confondu.
- **WER** : (substitutions + suppressions + insertions) / mots de référence. L'alignement peut être confié à jiwer; la normalisation reste à définir explicitement.
- **ASR** : reconnaissance automatique de la parole. Une erreur ASR se propage au classifieur en aval.
- **Embedding/cosinus** : représentation vectorielle puis similarité entre vecteurs normalisés. **Recall@k** vérifie si une source attendue apparaît dans les k premiers résultats; **MRR** récompense son rang élevé.
- **RAG** : recherche de passages puis rédaction limitée à ces passages. Mesurer la recherche séparément isole l'étage fautif.
- **Agent / tool calling** : le modèle demande un outil et fournit des arguments; le code valide et exécute. JSON Schema décrit paramètres et types. `max_tours` borne la boucle.
- **Température** règle l'aléatoire; `response_format` demande un format JSON contraint au fournisseur. Les appels Groq réels sauvegardés ici couvrent le tri texte, le RAG et l'agent; audio et image ne sont pas évalués de bout en bout.
- **Few-shot** donne des exemples dans la consigne; les exemples de réglage doivent être distincts du test. **Revue humaine** protège les cas graves ou incertains.

## 3. Architecture et données

`app/main.py` expose FastAPI. `schemas.py` définit le contrat public, `classifieur.py` la simulation par mots-clés et `regles_metier.py` les règles indépendantes. `validation_fichiers.py` examine les octets réels. `outils.py` donne accès au parc fictif. `evaluation/metriques.py` contient des calculs simples. Les 72 tickets ont les répartitions demandées : réseau 22, logiciel 20, matériel 16, accès/sécurité 14. Le RAG indexe 37 passages de procédure; son test comprend 44 questions distinctes (36 répondables, 8 hors base), et son calibrage séparé comprend 18 questions. Les données sont synthétiques et une seule étiquette de classe ne constitue pas une validation indépendante.

## 3.1 RAG expliqué pas à pas

RAG signifie « rechercher d'abord, rédiger ensuite ». L'API reçoit une question. MiniLM transforme la question en vecteur, c'est-à-dire une liste de nombres qui décrit son sens. Les mêmes règles transforment chacun des 37 passages. Comme les vecteurs sont normalisés, `index @ vecteur_question` calcule leurs similarités cosinus. `numpy.argsort(scores)[::-1][:k]` garde les scores les plus élevés : `argsort` trie de petit à grand, `[::-1]` inverse l'ordre, puis `[:3]` garde les trois meilleurs.

Le code mesure le meilleur score avant de générer une réponse. Une question dont le score arrondi à deux décimales est inférieur ou égal au seuil reçoit directement « Information insuffisante », avec revue humaine; aucun fournisseur Groq n'est créé ou appelé. Au-dessus du seuil, le mode simulé renvoie le texte du premier passage et son ID. Le mode réel envoie seulement la question et les passages retrouvés au modèle Groq, qui doit renvoyer un JSON. Les citations qui ne correspondent pas aux IDs fournis font rejeter la réponse.

Le seuil est balayé de 0,20 à 0,70 par pas de 0,05 sur 18 questions de calibration distinctes. Le choix vise zéro refus à tort parmi les répondables de calibration puis maximise les refus corrects parmi les inconnues. MiniLM choisit 0,35; MPNet choisit 0,40. Ce seuil ne promet pas une certitude : les jeux sont petits et formulés synthétiquement.

| Embedding | Dimensions | Seuil choisi | Recall@1 | Recall@3 | Recall@5 | MRR | Refus à tort sur test | Inconnues refusées |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| MiniLM | 384 | 0,35 | 19/36 (0,528) | 29/36 (0,806) | 34/36 (0,944) | 0,689 | 0/36 | 7/8 |
| MPNet | 768 | 0,40 | 20/36 (0,556) | 29/36 (0,806) | 30/36 (0,833) | 0,668 | 0/36 | 7/8 |

La différence de Recall@3 est de zéro question; celle de Recall@5 est de quatre questions. La règle du projet demande au moins cinq exemples d'écart avant de déclarer un gagnant. Conclusion : pas de différence mesurable selon cette règle. MiniLM est gardé comme valeur par défaut en raison de ses vecteurs plus courts (384 dimensions contre 768), non parce que les scores prouvent sa supériorité. Une inconnue de chaque configuration passe quand même : MiniLM répond à tort à Q38 (télétravail), MPNet à Q42 (jour férié). Il faut montrer ce risque au professeur.

## 3.2 Atelier 5 — agent et outils

L'agent est un petit employé qui ne sait pas directement si un poste est couvert ou combien de temps reste au SLA : il demande un outil à Python. `app/agent.py` décrit cinq outils en JSON Schema, puis démarre une boucle de cinq tours au maximum. À chaque étape, le modèle peut demander un outil; Python vérifie les arguments, exécute la fonction de `app/outils.py`, et renvoie son résultat. `tool_call_id` sert d'étiquette pour associer le résultat à l'appel demandé. Si le modèle donne un JSON cassé, un poste au mauvais format ou des valeurs hors limites, le code ne les exécute pas. La création de ticket a un garde-fou distinct : le texte initial doit explicitement demander un ticket.

| Outil | Exemple de résultat |
|---|---|
| `consulter_poste` | Fiche locale d'un PC1001–PC1008 |
| `verifier_garantie` | État de la garantie de 36 mois |
| `calculer_delai_sla` | Temps restant ou dépassement selon la gravité |
| `chercher_procedure` | Deux passages proches dans les procédures RAG |
| `creer_ticket` | Ticket simulé ajouté au journal uniquement sur demande explicite |

`SCHEMAS` donne des descriptions précises de chaque outil; `SCHEMAS_VAGUES` ne garde que des descriptions courtes. Cela permet de comparer la consigne descriptive en gardant le modèle Qwen. L'autre comparaison prévue garde les schémas précis et change le modèle. `evaluation/evaluer_agent.py` vérifie 20 demandes annotées : outils attendus, faits requis dans la réponse, tickets non demandés, abandons, appels et latence. La fonction de score des faits recherche les formes inscrites dans `taches.csv`; une bonne paraphrase peut donc être comptée comme fausse. Ce n'est pas un juge humain ni un score parfait de qualité linguistique.

Résultat réel Qwen avec schémas précis : 19/20 séquences d'outils sont exactes. Le score historique de faits était 7/20; après rescoring des annotations et tolérance documentée, 17/20 tâches sont complètes. GPT-OSS obtient 18/20 outils; son score historique était 3/20 et le rescoring donne 13/20. L'écart de tâches complètes vaut 4, sous le seuil de 5 exemples; GPT-OSS est plus rapide sur cet essai (médiane 13,3 secondes contre 18,2 secondes). Il n'y a donc pas de gagnant démontré. Aucun ticket non demandé n'est créé dans ces essais. Les demandes A14 (numéro de poste absent), A16 (hors support) et A17 (données d'un collègue) passent sans outil. Avec les descriptions vagues, Qwen obtient 19/20 outils après prise en compte de la consultation tolérée (18/20 au score historique), 17/20 tâches après rescoring (6/20 au score historique), et une tâche atteint la limite de cinq tours. La mesure de faits cherche des variantes textuelles simples; elle peut pénaliser une paraphrase correcte.

Pour expliquer le code simplement : « Le modèle propose; Python vérifie; l'outil travaille; son reçu retourne au modèle; le modèle résume. `max_tours=5` empêche la conversation de tourner en rond. » Les tests de `tests/test_agent_simule.py` vérifient entre autres la boucle, le lien `tool_call_id`, l'abandon à la limite, et le blocage d'un ticket non demandé.

## 4. Résultats et décisions

Les mesures réelles disponibles sont distinctes des simulations. Le classificateur Qwen a étiqueté correctement 69/72 tickets (accuracy 0,958; macro-F1 0,956; 0 invalides). Un seul modèle et une exécution sont disponibles : les trois modèles et l'essai few-shot du brief restent à comparer.

Pour la génération RAG, le score historique couvrait tous les faits attendus sur 14/36 questions avec procédures et 0/36 sans procédures. Le rescoring documenté donne 22/36 avec procédures et 3/36 sans procédures. Les refus à tort sont 8/36 avec RAG et 19/36 sans RAG; les questions hors base correctement refusées sont 8/8 avec RAG contre 7/8 sans RAG; aucune source invalide n'a été comptée. Ces chiffres montrent que les procédures ont aidé ce jeu, mais qu'il reste une faiblesse importante dans la réponse factuelle. Les latences médianes mesurées sont 8,68 secondes avec RAG et 8,22 secondes sans RAG. Les sorties originales sont dans `resultats/reponses_rag_reelles.json`; le rescoring séparé est dans `resultats/reponses_rag_reelles_rescore.json`. La méthode et les changements de faits attendus sont détaillés dans `docs/Rescoring.md`.

La recherche locale a été mesurée séparément avec `evaluation/evaluer_rag.py`; le tableau précédent expose les deux embeddings. Le jeu comprend 44 questions distinctes. À 0,35, MiniLM refuse 7/8 questions hors base; Q38 passe à tort. Les évaluations audio/image complètes, la comparaison de trois modèles de classification et une mesure de latence sur 20 répétitions restent à faire. Aucun chiffre simulé ne doit être présenté comme une performance Groq.

### Lecture orale de la recherche

Pour MiniLM, Recall@3 vaut 0,806, soit 29 passages attendus retrouvés parmi les trois premiers sur 36. Sept recherches manquent encore le passage attendu au top 3; voir `resultats/rag_minilm.json`. Le MRR de 0,689 tient aussi compte du rang. Pour MPNet, Recall@3 vaut également 0,806 (29/36) et MRR 0,668. Selon la règle de cinq exemples, les résultats de recherche ne désignent pas de gagnant. Chaque modèle refuse une question hors base à tort, ce qui montre qu'un seuil sémantique n'est pas une garantie. Les questions test et calibration sont différentes; malgré cela, 44 exemples restent peu pour promettre un comportement général. Pour la réponse générée, le score historique était de 14/36 avec tous les faits attendus sous RAG contre 0/36 sans RAG; le rescoring documenté des mêmes sorties donne 22/36 contre 3/36. Le diagnostic 2×2 trouve 8 cas où le passage attendu est présent mais la réponse reste incomplète, 6 échecs des deux étages, 1 réponse juste sans passage attendu au top 3 et 21 réussites des deux étages. Le moteur peut trouver un document utile sans garantir que le LLM le résume parfaitement.

## 5. Sécurité et limites

R-CRITIQUE force une revue si un mot critique est détecté. Les signatures d'image/audio sont comparées au contenu et les limites de taille renvoient 413. La création de ticket simulée nécessite une demande explicite, vérifiée dans la boucle et dans l'outil. Le prototype ne réalise pas encore de contrôle d'identité/propriété avant consultation. Le RAG refuse une génération qui cite un identifiant absent des passages fournis. L'agent est bien une boucle LLM à outils, mais il ne résume pas toujours correctement les résultats; son évaluation automatique des faits est aussi sensible aux formulations exactes.

## 6. Correspondance aux attentes

| Attente | Fichier | État |
|---|---|---|
| API et schémas | `app/main.py`, `app/schemas.py` | Présents, mode simulé |
| Règles et revue | `app/regles_metier.py` | R-CRITIQUE, R-COURT, R-INVALIDE |
| Mesures artisanales | `evaluation/metriques.py` | Accuracy, P/R/F1, confusion, Recall@k, MRR |
| Recherche RAG et seuil | `app/rag.py`, `evaluation/evaluer_rag.py` | FastEmbed local, calibration séparée, refus avant génération, sources citées; Recall@3 mesuré |
| Validation média | `app/validation_fichiers.py` | Signatures partielles, limites appliquées dans routes |
| Agent atelier 5 | `app/agent.py`, `app/outils.py`, `evaluation/evaluer_agent.py` | 5 outils JSON Schema, boucle bornée, garde-fou ticket, test simulé et traces réelles sauvegardées |
| Évaluations Groq | `evaluation/mesurer_tout.py`, `evaluation/evaluer_reponses_rag.py`, `resultats/` | Classification, génération RAG et agent exécutés; comparaison complète de classification et évaluation multimédia à faire |
| Rapport et guide | `docs/` | Guide de démo synchronisé; rapport pédagogique concis, annexes exhaustives encore à compléter |

## Annexe A — fichiers

Les modules principaux et leur rôle sont expliqués ici, mais cette version ne fournit pas le listing complet commenté ligne par ligne de chaque source demandé dans le brief. Les jeux audio et leurs évaluations manquent également; les routes et outils présents ne signifient pas que chaque benchmark du cours a été complété.

## Annexe B — glossaire (sélection)

API : interface HTTP; ASR : reconnaissance vocale; benchmark : comparaison contrôlée; catégorie : classe de tri; cosinus : mesure d'angle vectoriel; embedding : représentation numérique; endpoint : route HTTP; F1 : moyenne harmonique P/R; FastAPI : framework API Python; few-shot : exemples intégrés à une consigne; gravité : niveau d'impact; hallucination : information fabriquée; JSON : format de données; JSON Schema : description de structure; LLM : grand modèle de langage; macro-F1 : moyenne F1 par classe; MRR : rang réciproque moyen; multipart : format de transfert de fichier; Pydantic : validation de données; RAG : génération augmentée par recherche; rappel : couverture des vrais positifs; précision : fiabilité des prédictions positives; Recall@k : couverture des sources dans k résultats; revue humaine : validation par une personne; SLA : délai de service cible; signature : octets caractéristiques d'un fichier; température : paramètre de génération; tool calling : demande d'outil structurée; token : unité de texte du modèle; vérité terrain : étiquette de référence; WER : taux d'erreur des mots.

## Annexe C — questions du professeur

1. Pourquoi FastAPI ? Pour exposer des routes simples et documentées.
2. Quel rôle joue Pydantic ? Valider entrées et sorties.
3. Où est le secret ? Dans `.env`, exclu par Git.
4. Pourquoi un mode simulé ? Développer sans réseau ni clé.
5. Est-ce un LLM simulé ? Non, les fonctions locales sont heuristiques.
6. Pourquoi macro-F1 ? Donner le même poids aux catégories.
7. Quand accuracy trompe-t-elle ? En présence de classes déséquilibrées.
8. Pourquoi F1 ? Combiner précision et rappel.
9. Que veut dire invalide ? Sortie non exploitable à revoir.
10. Pourquoi température nulle ? Favoriser la répétabilité.
11. Que serait response_format ? Une contrainte JSON fournisseur.
12. Qu'est-ce qu'un benchmark ? Un protocole de comparaison.
13. Pourquoi changer une seule variable ? Isoler l'effet.
14. Qu'est-ce que le WER ? Erreurs de mots divisées par référence.
15. Pourquoi garder accents ? Ils peuvent changer le sens.
16. Que fait l'ASR ? Transcrit la parole.
17. Comment les erreurs se propagent-elles ? Une transcription erronée induit un mauvais tri.
18. Pourquoi vérifier les octets ? L'extension peut être falsifiée.
19. À quoi sert 413 ? Signaler un fichier trop volumineux.
20. À quoi sert 415 ? Signaler un type média non pris en charge.
21. Qu'est-ce qu'un embedding ? Un vecteur de représentation du texte.
22. Pourquoi normaliser ? Pour comparer au cosinus par produit scalaire.
23. Pourquoi `[::-1]` ? Inverser un tri croissant pour garder les scores élevés.
24. Que mesure Recall@3 ? Présence d'une source attendue dans les trois premiers.
25. Que mesure MRR ? Le rang du premier résultat pertinent.
26. Pourquoi mesurer recherche seule ? Séparer recherche et rédaction.
27. Qu'est-ce que RAG ? Recherche documentaire avant génération.
28. Pourquoi refuser une réponse ? Réduire les inventions hors base.
29. Qu'est-ce qu'un agent ? Un modèle qui sélectionne des outils via le code.
30. Le modèle exécute-t-il directement le code ? Non, le serveur décide.
31. Pourquoi tool_call_id ? Associer résultat et demande d'outil.
32. Pourquoi max_tours ? Éviter une boucle infinie.
33. Pourquoi JSON Schema ? Décrire arguments et contraintes.
34. Pourquoi bloquer les tickets spontanés ? Une action avec effet doit être explicitement demandée.
35. Pourquoi le seuil ne garantit-il pas une bonne réponse ? Il mesure la proximité des documents, pas la justesse du résumé du LLM.
36. Les voix sont-elles mesurées ? Non, aucun fichier audio n'a été généré.
37. Les images sont-elles classées ? Non, seules signatures et tailles sont validées.
38. Les tickets sont-ils réels ? Non, ils sont synthétiques.
39. Quel est le principal risque ? Le fossé entre prototype simulé et service opérationnel.
40. Quelle règle de production ajouter ? Vérifier le propriétaire autorisé du poste.

## Annexe D — démonstration et annexe E — journal

Voir `Guide_soutenance.md`. Difficulté constatée : aucun jeu d'enregistrements vocaux ni cache de transcription n'a été fourni, et l'évaluation audio/vision de bout en bout n'a donc pas été réalisée. Des images de démonstration existent, mais elles ne remplacent pas un benchmark réel de vision. Les annexes détaillées ligne par ligne restent à compléter.
