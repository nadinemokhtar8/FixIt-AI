# Guide de soutenance — 10 minutes

> Le prototype livré est partiellement simulé. Ne présenter aucun chiffre local comme performance d'un modèle LLM.

| Minute | Démonstration et phrase à dire |
|---|---|
| 0–1 | Présenter Solenis et l’objectif : assister le tri, l’accès aux procédures et quelques consultations locales. |
| 1–2 | Ouvrir `/docs`, montrer `GET /sante` et expliquer le contrat Pydantic. |
| 2–3 | `POST /incident` avec `Le Wi-Fi se déconnecte sans arrêt` ; expliquer le tri par mots-clés simulé. |
| 3–4 | `POST /incident` avec `ransomware chiffre les fichiers` ; R-CRITIQUE impose la revue humaine. |
| 4–5 | `POST /question` avec `Quelle est la durée de garantie ?` ; FastEmbed cherche les procédures, renvoie l'extrait et cite son identifiant (P14 attendu). |
| 5–6 | `POST /question` avec `Pouvez-vous réparer ma voiture ?` ; score sous 0,35, refus avant l'appel Groq. Mentionner Q38 sur le télétravail comme faux positif mesuré. |
| 6–7 | Montrer la validation d’image/audio : signature réelle, 413 taille, 415 type inconnu. |
| 7–8 | Montrer `/agent` pour `Consulte le poste PC1001`, puis expliquer pourquoi la création de ticket reste protégée. |
| 8–9 | Lancer `python -m evaluation.demo_rag` pour la réponse P14, le refus et le faux positif connu; puis expliquer Recall@3 et le seuil 0,35. |
| 9–10 | Montrer `python -m evaluation.mesurer_tout --simule`; distinguer la recherche locale et les performances d'un LLM. |

Commandes : `python -m uvicorn app.main:app --reload`, puis ouvrir `http://127.0.0.1:8000/docs`. Pour exécuter les cas positifs et les rejets attendus : `python tests/test_demo_prof.py`. La recherche RAG fonctionne hors réseau une fois le modèle FastEmbed téléchargé une première fois.

## Cas réussis et cas refusés à montrer

- Réussite : `POST /incident` avec `{"texte":"Le Wi-Fi est lent dans le bureau"}` donne `reseau`.
- Revue humaine : `POST /incident` avec `{"texte":"ransomware chiffre les fichiers du service"}` déclenche `R-CRITIQUE`.
- Rejet de formulaire : `POST /incident` avec `{"texte":"ok"}` donne HTTP 422.
- Refus documentaire : `Pouvez-vous réparer ma voiture ?` renvoie « Information insuffisante » sous le seuil.
- Faux positif mesuré : Q38 sur le télétravail est rapprochée à tort d'un passage réseau. Avec MiniLM, aucune répondable ne passe sous le seuil sur le test.
- Rejet du faux fichier : `python tests/test_demo_prof.py` vérifie qu'un faux PNG reçoit HTTP 415.
- Rejet de la taille : le même script vérifie HTTP 413 pour un fichier trop grand.

Un cas refusé correctement est une réussite du test. Il ne faut pas casser le programme exprès devant le professeur.

## Réponses courtes

- **Pourquoi macro-F1 ?** Chaque classe pèse également, même si les classes sont déséquilibrées.
- **Pourquoi température 0 ?** Le code passe zéro aux requêtes Groq pour rendre les réponses moins variables; aucune vraie requête Groq n'a encore été faite.
- **Pourquoi invalide ?** Une sortie mal formée ne doit pas être réparée à la main; elle déclenche une revue.
- **Pourquoi signature binaire ?** Une extension de fichier peut mentir.
- **Limite principale ?** Les routes audio et image ont un fournisseur réel raccordé, mais aucun appel réel ni benchmark multimédia n'a encore été exécuté.
- **Pourquoi RAG ?** Il cherche les procédures avant de répondre et cite la source pour qu'on puisse vérifier.
- **Pourquoi le seuil 0,35 ?** Parmi les seuils sans faux refus sur les 18 questions de calibration, il refuse le plus de questions hors base. Sur le jeu de 44 questions, MiniLM ne refuse aucune des 36 répondables mais laisse passer une question hors base; il refuse correctement les 7 autres. MPNet donne aussi 29/36 au Recall@3.
- **Qu'est-ce qui manque en RAG ?** L'évaluation de la justesse des réponses générées et la comparaison de tous les embeddings; la recherche et le refus sont mesurés.
- Pour mesurer la recherche : `python -m evaluation.evaluer_rag` (ou `--modele mpnet`). Pour évaluer Groq avec/sans procédures après configurer la clé : `python -m evaluation.evaluer_reponses_rag --reel --modele qwen/qwen3.8-27b`.
- **Pourquoi température 0 ?** Le code passe zéro aux requêtes Groq pour rendre les réponses moins variables; aucune vraie requête Groq n'a encore été faite.
