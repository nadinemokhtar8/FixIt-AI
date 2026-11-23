# FixIT AI — rapport pédagogique (version initiale)

## 1. Présentation

FixIT AI est un prototype d'assistant pour le service informatique fictif Solenis. Il propose six routes HTTP : santé, tri texte, audio, image, question documentaire et agent. Le mode simulé est le mode par défaut. Groq est raccordé au tri texte, à l'audio, à l'image et à la génération RAG, mais aucune requête Groq n'a été exécutée. La recherche RAG locale utilise FastEmbed, le cosinus, des passages sourcés et un seuil calibré. L'agent n'est pas encore une boucle LLM.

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
- **Température** règle l'aléatoire; `response_format` demande un format JSON contraint au fournisseur. Les appels Groq sont raccordés au tri, à l'audio, à l'image et au RAG, mais aucun appel réel n'a été exécuté dans cette livraison.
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

## 4. Résultats et décisions

**Aucun benchmark de modèle génératif réel n'a été exécuté.** `resultats/sortie_mesures.txt` porte l'en-tête obligatoire de mode simulé. Les valeurs de classification sont celles d'une heuristique locale, non représentatives de Groq. La recherche locale a été mesurée avec `evaluation/evaluer_rag.py`; le tableau précédent expose les deux embeddings. Le jeu d'évaluation comprend 44 questions distinctes. À 0,35, MiniLM refuse 7/8 questions hors base; Q38 passe à tort. Le script `evaluation/evaluer_reponses_rag.py` compare avec et sans procédures, mais il n'a pas été exécuté faute de clé Groq. Les comparaisons texte, voix/images, agent et latence restent à implémenter. Aucun résultat Groq n'est revendiqué.

### Lecture orale de la recherche

Pour MiniLM, Recall@3 vaut 0,806, soit 29 passages attendus retrouvés parmi les trois premiers sur 36. Sept recherches manquent encore le passage attendu au top 3; voir `resultats/rag_minilm.json`. Le MRR de 0,689 tient aussi compte du rang. Pour MPNet, Recall@3 vaut également 0,806 (29/36) et MRR 0,668. Selon la règle de cinq exemples, les résultats de recherche ne désignent pas de gagnant. Chaque modèle refuse une question hors base à tort, ce qui montre qu'un seuil sémantique n'est pas une garantie. Les questions test et calibration sont différentes; malgré cela, 44 exemples restent peu pour promettre un comportement général.

## 5. Sécurité et limites

R-CRITIQUE force une revue si un mot critique est détecté. Les signatures d'image/audio sont comparées au contenu et les limites de taille renvoient 413. La création de ticket simulée nécessite un verbe explicite et le mot ticket. Le prototype ne réalise pas encore de contrôle d'identité/propriété avant consultation. Le RAG effectue la recherche et le refus avec FastEmbed; il refuse aussi une génération qui cite un identifiant absent des passages fournis. Le script d'évaluation des réponses est écrit mais n'a pas été exécuté sans clé Groq. L'agent est un détecteur de motif et non une boucle de tool calling LLM.

## 6. Correspondance aux attentes

| Attente | Fichier | État |
|---|---|---|
| API et schémas | `app/main.py`, `app/schemas.py` | Présents, mode simulé |
| Règles et revue | `app/regles_metier.py` | R-CRITIQUE, R-COURT, R-INVALIDE |
| Mesures artisanales | `evaluation/metriques.py` | Accuracy, P/R/F1, confusion, Recall@k, MRR |
| Recherche RAG et seuil | `app/rag.py`, `evaluation/evaluer_rag.py` | FastEmbed local, calibration séparée, refus avant génération, sources citées; Recall@3 mesuré |
| Validation média | `app/validation_fichiers.py` | Signatures partielles, limites appliquées dans routes |
| Rapport et guide | `docs/` | Version initiale, annexes détaillées à compléter |

## Annexe A — fichiers

Les fichiers principaux sont commentés en français et les fonctions principales ont des docstrings. Cette version ne fournit pas encore de listing commenté ligne par ligne de chaque source; le rapport doit être complété après implémentation des modules manquants.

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
35. Pourquoi ne pas revendiquer un seuil ? La recherche sémantique n'est pas raccordée.
36. Les voix sont-elles mesurées ? Non, aucun fichier audio n'a été généré.
37. Les images sont-elles classées ? Non, seules signatures et tailles sont validées.
38. Les tickets sont-ils réels ? Non, ils sont synthétiques.
39. Quel est le principal risque ? Le fossé entre prototype simulé et service opérationnel.
40. Quelle règle de production ajouter ? Vérifier le propriétaire autorisé du poste.

## Annexe D — démonstration et annexe E — journal

Voir `Guide_soutenance.md`. Difficulté constatée : aucun interpréteur PDF/Markdown et aucun exécutable TTS local n'étaient présents au premier inventaire. Les jeux audio et image restent des manifestes vides; les PDF et annexes complètes demandent une génération finale après implémentation complète.
