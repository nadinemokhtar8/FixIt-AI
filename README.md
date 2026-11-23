# FixIT AI

Prototype pédagogique de tri d'incidents, recherche dans des procédures et agent à outils. Le mode par défaut est simulé et ne produit aucune mesure de modèle réel.

## Installation et lancement

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python tests/tout.py
python -m evaluation.mesurer_tout --simule
uvicorn app.main:app --reload
```

Ouvrir http://127.0.0.1:8000/docs. Pour le mode réel, ajouter `GROQ_API_KEY` dans `.env`, définir `FIXIT_MODE=reel`, puis lancer `python -m evaluation.mesurer_tout --reel`. Les résultats simulés sont pédagogiques et ne doivent jamais être interprétés comme des performances de LLM.

## Routes

- `GET /sante`
- `POST /incident` JSON `{"texte":"Le VPN ne se connecte plus"}`
- `POST /incident/audio` multipart `fichier`
- `POST /incident/image` multipart `fichier` (reconnaissance simulée limitée)
- `POST /question` JSON `{"question":"Quelle est la durée de garantie ?"}`
- `POST /agent` JSON `{"demande":"Consulte le poste PC1001"}`

Les jeux de données synthétiques sont sous `data/`. Métriques artisanales sous `evaluation/`; résultats sous `resultats/`.
