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

Commandes : `uvicorn app.main:app --reload`, puis ouvrir `http://127.0.0.1:8000/docs`. Pour la démo hors réseau, toutes les routes actuellement implémentées sont locales.

## Réponses courtes

- **Pourquoi macro-F1 ?** Chaque classe pèse également, même si les classes sont déséquilibrées.
- **Pourquoi température 0 ?** Pour limiter la variabilité; le fournisseur réel n'est pas encore raccordé dans cette version.
- **Pourquoi invalide ?** Une sortie mal formée ne doit pas être réparée à la main; elle déclenche une revue.
- **Pourquoi signature binaire ?** Une extension de fichier peut mentir.
- **Limite principale ?** Les routes multimédia validées ne font pas encore de transcription ni de vision réelle.
