# Guide de soutenance — 10 minutes

> Le prototype livré est partiellement simulé. Ne présenter aucun chiffre local comme performance d'un modèle LLM.

| Minute | Démonstration et phrase à dire |
|---|---|
| 0–1 | Présenter Solenis et l’objectif : assister le tri, l’accès aux procédures et quelques consultations locales. |
| 1–2 | Ouvrir `/docs`, montrer `GET /sante` et expliquer le contrat Pydantic. |
| 2–3 | `POST /incident` avec `Le Wi-Fi se déconnecte sans arrêt` ; expliquer le tri par mots-clés simulé. |
| 3–4 | `POST /incident` avec `ransomware chiffre les fichiers` ; R-CRITIQUE impose la revue humaine. |
| 4–5 | `POST /question` avec `Quelle est la durée de garantie ?` ; source P14. |
| 5–6 | `POST /question` avec `Quelle est la politique de télétravail ?` ; information insuffisante. |
| 6–7 | Montrer la validation d’image/audio : signature réelle, 413 taille, 415 type inconnu. |
| 7–8 | Montrer `/agent` pour `Consulte le poste PC1001`, puis expliquer pourquoi la création de ticket reste protégée. |
| 8–9 | Montrer `python -m evaluation.mesurer_tout --simule`; préciser que cette heuristique ne mesure pas Groq. |
| 9–10 | Expliquer le plan de mesures réelles à implémenter et les limites des jeux synthétiques. |

Commandes : `python -m uvicorn app.main:app --reload`, puis ouvrir `http://127.0.0.1:8000/docs`. Pour exécuter les cas positifs et les rejets attendus : `python tests/test_demo_prof.py`. Pour la démo hors réseau, utiliser le mode simulé.

## Cas réussis et cas refusés à montrer

- Réussite : `POST /incident` avec `{"texte":"Le Wi-Fi est lent dans le bureau"}` donne `reseau`.
- Revue humaine : `POST /incident` avec `{"texte":"ransomware chiffre les fichiers du service"}` déclenche `R-CRITIQUE`.
- Rejet de formulaire : `POST /incident` avec `{"texte":"ok"}` donne HTTP 422.
- Refus documentaire : question sur le télétravail renvoie « Information insuffisante ».
- Rejet du faux fichier : `python tests/test_demo_prof.py` vérifie qu'un faux PNG reçoit HTTP 415.
- Rejet de la taille : le même script vérifie HTTP 413 pour un fichier trop grand.

Un cas refusé correctement est une réussite du test. Il ne faut pas casser le programme exprès devant le professeur.

## Réponses courtes

- **Pourquoi macro-F1 ?** Chaque classe pèse également, même si les classes sont déséquilibrées.
- **Pourquoi température 0 ?** Pour limiter la variabilité; le fournisseur réel n'est pas encore raccordé dans cette version.
- **Pourquoi invalide ?** Une sortie mal formée ne doit pas être réparée à la main; elle déclenche une revue.
- **Pourquoi signature binaire ?** Une extension de fichier peut mentir.
- **Limite principale ?** Les routes multimédia validées ne font pas encore de transcription ni de vision réelle.
