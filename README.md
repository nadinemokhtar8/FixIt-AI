# FixIT AI

Prototype pédagogique de tri d'incidents, recherche RAG dans des procédures et agent à outils. Le mode par défaut est simulé. La recherche utilise FastEmbed localement et le seuil de refus est calibré sur des questions séparées; ces résultats ne mesurent pas un LLM générateur. Groq est raccordé au tri texte, à l'audio, à l'image et à la génération RAG; les comparaisons complètes ne sont pas encore raccordées.

## Installation et lancement

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python tests/tout.py
python -m evaluation.mesurer_tout --simule
python -m evaluation.evaluer_rag
python -m uvicorn app.main:app --reload
```

Ouvrir http://127.0.0.1:8000/docs. Au premier lancement, FastEmbed peut télécharger MiniLM (384 dimensions); il sera ensuite mis en cache localement. Pour utiliser Groq, ajouter `GROQ_API_KEY` dans `.env` et définir `FIXIT_MODE=reel`. La commande `python -m evaluation.mesurer_tout --reel` ne lance pas encore les comparaisons complètes. La mesure RAG évalue seulement la recherche locale, pas les réponses d'un LLM.

Pour préparer la démonstration orale, lire [le guide simplifié en anglais](docs/Study_Guide_Simple_English.md). Pour les exemples réussis et refusés exécutables, lancer `python tests/test_demo_prof.py`.

Pour mesurer Recall@1/3/5, MRR, le seuil et les passages manqués, lancer `python -m evaluation.evaluer_rag`. Les résultats sont écrits dans `resultats/rag.json`.

Démo orale RAG avec un cas répondu, un refus et le faux positif connu Q38 : `python -m evaluation.demo_rag`.

Lancer l'évaluation des réponses (sans inventer de résultat simulé) : `python -m evaluation.evaluer_reponses_rag`. Après avoir configuré `.env` avec une vraie clé Groq, lancer `python -m evaluation.evaluer_reponses_rag --reel --modele qwen/qwen3.8-27b`. Cela compare la réponse sans procédures à la réponse RAG; les appels sont pausés selon les limites configurées et le parcours complet peut prendre plusieurs minutes.

## Routes

- `GET /sante`
- `POST /incident` JSON `{"texte":"Le VPN ne se connecte plus"}`
- `POST /incident/audio` multipart `fichier`
- `POST /incident/image` multipart `fichier` (reconnaissance simulée limitée)
- `POST /question` JSON `{"question":"Quelle est la durée de garantie ?"}`
- `POST /agent` JSON `{"demande":"Consulte le poste PC1001"}`

Les jeux de données synthétiques sont sous `data/`. Métriques artisanales sous `evaluation/`; résultats sous `resultats/`.
