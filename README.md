# FixIT AI

Prototype pédagogique des ateliers 1 à 5 : API, tri d'incidents, validation multimédia, RAG et agent avec outils. Le mode par défaut est simulé. Des mesures Groq réelles sont sauvegardées pour le tri, les réponses RAG et trois configurations de l'agent; les évaluations audio et image complètes et plusieurs comparaisons de modèles restent à faire.

## Installation et lancement

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python tests/tout.py
python -m evaluation.mesurer_tout --simule
python -m evaluation.evaluer_rag
python -m uvicorn app.main:app --reload
```

Ouvrir http://127.0.0.1:8000/docs. Au premier lancement, FastEmbed peut télécharger MiniLM; il sera ensuite mis en cache localement. Pour utiliser Groq, ajouter `GROQ_API_KEY` dans `.env` et ne jamais partager ce fichier. L'agent accepte aussi `{"demande":"Consulte le poste PC1001","mode":"reel"}` pour un appel réel, ou `"mode":"simule"` pour une démo hors réseau.

Pour préparer la démonstration orale, lire [le guide simplifié en anglais](docs/Study_Guide_Simple_English.md). Pour les exemples réussis et refusés exécutables, lancer `python tests/test_demo_prof.py`.

Pour le guide complet de démonstration, questions probables et déroulé du professeur : [Guide de soutenance](docs/Guide_soutenance.md). La correction documentée des annotations et des scores est dans [Rescoring](docs/Rescoring.md). Les résultats consolidés et le diagnostic 2×2 sont `resultats/sortie_mesures.txt` et `resultats/diagnostic_rag.txt`.

Pour mesurer Recall@1/3/5, MRR, le seuil et les passages manqués, lancer `python -m evaluation.evaluer_rag`. Les résultats sont écrits dans `resultats/rag.json`.

Démo orale RAG avec un cas répondu, un refus et le faux positif connu Q38 : `python -m evaluation.demo_rag`.

Lancer l'évaluation des réponses RAG : `python -m evaluation.evaluer_reponses_rag --reel --modele qwen/qwen3.8-27b`. Cela compare sans procédures et avec RAG sur les mêmes questions. Un run a déjà été sauvegardé dans `resultats/reponses_rag_reelles.json`.

## Workshop 5 — agent à outils

L'agent dispose de cinq outils dans `app/outils.py` : consulter un poste, vérifier sa garantie, calculer un délai SLA, chercher une procédure et créer un ticket. `app/agent.py` décrit les outils en JSON Schema, exécute une boucle limitée à cinq tours, valide les arguments et bloque la création d'un ticket sans demande explicite.

Évaluation hors réseau :

```powershell
python -m evaluation.evaluer_agent --configuration tout
```

Évaluation Groq réelle pour une configuration :

```powershell
python -m evaluation.evaluer_agent --reel --configuration qwen_precis
python -m evaluation.evaluer_agent --reel --configuration oss_precis
python -m evaluation.evaluer_agent --reel --configuration qwen_vague
```

Les JSON sauvegardent les traces et les scores dans `resultats/`. Les scores historiques enregistrés donnent Qwen précis 7/20 tâches complètes; après correction expliquée des annotations et prise en compte de la tolérance de consultation, le rescoring donne 17/20. GPT-OSS précis passe de 3/20 à 13/20; Qwen vague passe de 6/20 à 17/20. Les traces d'origine ne sont pas modifiées. Aucun ticket non demandé; les tâches A14, A16 et A17 sont refusées sans appel d'outil. Ces chiffres sont une mesure réelle de cette exécution, pas une garantie générale.

## État des mesures

- Tri : Qwen a obtenu 69/72 tickets corrects (accuracy 0,958; macro-F1 0,956). La comparaison complète des trois modèles et du few-shot n'est pas encore faite.
- RAG recherche : `resultats/rag_minilm.json` et `resultats/rag_mpnet.json` contiennent Recall@k, MRR et les seuils. Les deux modèles ont Recall@3 de 29/36.
- RAG génération après rescoring documenté : 22/36 questions répondables ont tous les faits attendus avec RAG, contre 3/36 sans documents; 8/8 questions hors base ont été refusées avec RAG. Le score historique était 14/36 et 0/36. Voir `resultats/reponses_rag_reelles_rescore.json` et `docs/Rescoring.md`.
- Diagnostic RAG 2×2 : parmi les 36 questions, 21 ont une source attendue dans le top 3 et une réponse correcte, 8 ont la source mais une réponse incomplète/fausse, 1 réponse est correcte sans passage attendu au top 3, et 6 ont raté les deux étages. Le premier chantier mesuré est donc la rédaction ancrée dans les sources. Voir `resultats/diagnostic_rag.txt`.
- Média : validation des signatures et tailles existe, mais les fichiers audio et les évaluations multimédia de bout en bout restent incomplets.

Lire [le guide de soutenance](docs/Guide_soutenance.md) pour le récit, les requêtes à coller dans Swagger, les tests positifs/négatifs et les limites à expliquer.

## Routes

- `GET /sante`
- `POST /incident` JSON `{"texte":"Le VPN ne se connecte plus"}`
- `POST /incident/audio` multipart `fichier`
- `POST /incident/image` multipart `fichier` (reconnaissance simulée limitée)
- `POST /question` JSON `{"question":"Quelle est la durée de garantie ?"}`
- `POST /agent` JSON `{"demande":"Consulte le poste PC1001"}`

Les jeux de données synthétiques sont sous `data/`. Métriques artisanales sous `evaluation/`; résultats sous `resultats/`.
