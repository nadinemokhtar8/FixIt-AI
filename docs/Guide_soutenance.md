# Guide de démo FixIT AI — histoire et commandes

## L'histoire à raconter

« Imaginez l'équipe informatique d'une entreprise. Chaque jour, elle reçoit des problèmes écrits, des questions sur les procédures et des demandes de dépannage. FixIT AI est un petit réceptionniste numérique : il dirige le ticket vers la bonne équipe, demande de l'aide humaine pour les alertes critiques, cherche une réponse dans les procédures, et peut appeler des outils locaux. Il n'invente pas un grand système de production : c'est un prototype pédagogique mesuré sur des données synthétiques. »

Les ateliers sont les pièces de cette histoire : l'atelier 1 donne une porte Web et des formulaires; l'atelier 2 trie les tickets; l'atelier 3 contrôle les fichiers multimédias; l'atelier 4 cherche dans le classeur des procédures; l'atelier 5 donne au modèle des outils, sous le contrôle du code Python.

## Préparer la démo

Dans PowerShell, ouvre le dossier du projet :

```powershell
cd C:\Users\nadin\Documents\ChatGPT\ML
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python tests/tout.py
python -m uvicorn app.main:app --reload
```

Utilise Python 3.13 pour ce venv (commande `py -3.13`); l'essai avec Python 3.14 échoue au démarrage dans la combinaison FastAPI/Pydantic installée.

Laisse le serveur tourner. Ouvre **http://127.0.0.1:8000/docs**. C'est le panneau de démonstration : ouvre une route, clique **Try it out**, colle le JSON et clique **Execute**. Arrête le serveur avec `Ctrl+C` après la démo.

## Déroulé de 10 minutes

| Temps | Ce que tu montres | Petite phrase à dire |
|---|---|---|
| 0–1 min | Présenter le problème et les cinq ateliers | « On transforme les demandes IT en étapes simples que l'on peut tester. » |
| 1–2 min | `GET /sante`, puis les schémas Pydantic dans `app/schemas.py` | « Le schéma est le formulaire : il refuse une entrée trop courte avant qu'elle aille plus loin. » |
| 2–3 min | `POST /incident` avec le cas Wi-Fi ci-dessous | « Le ticket rejoint l'équipe réseau. En mode simulé, ce tri repose sur des règles locales. » |
| 3–4 min | `POST /incident` avec le cas ransomware | « Une règle écrite en Python force la revue humaine; le modèle ne peut pas effacer l'alerte. » |
| 4–5 min | `POST /question` avec la question garantie | « Le RAG trouve un passage, puis répond en citant son identifiant. » |
| 5–6 min | `POST /question` avec une question hors base | « Le score est sous le seuil, donc on refuse avant même d'appeler le LLM. » |
| 6–7 min | `POST /agent` avec PC1001 | « Le modèle peut demander un outil; Python vérifie et exécute. Cinq outils sont décrits en JSON Schema. » |
| 7–8 min | Montrer les garde-fous agent et `tests/test_agent_simule.py` | « Un ticket ne peut être créé que si la personne le demande clairement. La boucle s'arrête après cinq tours. » |
| 8–9 min | Montrer les métriques enregistrées ci-dessous | « Je sépare les résultats simulés des vrais appels Groq, et je dis aussi où le système échoue. » |
| 9–10 min | Montrer un rejet 415 ou les tests | « Le mauvais fichier est rejeté proprement : c'est un test réussi, pas un plantage. » |

## Exemples à coller dans `/docs`

### Atelier 2 : ticket qui passe

Route `POST /incident` :

```json
{"texte":"Le Wi-Fi se déconnecte sans arrêt dans le bureau"}
```

Attendu : catégorie `reseau` et traitement normal.

### Atelier 2 : alerte revue par un humain

Route `POST /incident` :

```json
{"texte":"Ransomware, les fichiers du service sont chiffrés"}
```

Attendu : gravité 5, statut `revue_humaine`, règle `R-CRITIQUE`. Explique : « La règle critique est dans le code Python. C'est le garde-fou qui reprend la main. »

### Atelier 1 : formulaire invalide

Route `POST /incident` :

```json
{"texte":"ok"}
```

Attendu : HTTP 422 car le texte ne respecte pas la taille minimale.

### Atelier 4 : réponse trouvée dans un document

Route `POST /question` :

```json
{"question":"Quelle est la durée de garantie ?"}
```

Attendu : le passage P14 parle de garantie de 36 mois. En mode simulé, le texte trouvé est renvoyé directement; en mode réel, le LLM rédige depuis les passages reçus.

### Atelier 4 : question hors base, réponse sûre

Route `POST /question` :

```json
{"question":"Pouvez-vous réparer ma voiture ?"}
```

Attendu : « Information insuffisante ». C'est un refus correct. Évite la politique de télétravail pour la démo de refus : Q38 est un faux positif connu où un passage réseau sans rapport dépasse le seuil.

### Atelier 5 : l'agent consulte un poste

Route `POST /agent` :

```json
{"demande":"Consulte le poste PC1001","mode":"simule"}
```

Attendu : l'appel à l'outil `consulter_poste`, puis le résultat de la fiche locale. Le mode simulé ne consomme pas de Groq.

Pour observer une vraie décision de tool calling, après avoir mis une clé dans `.env`, remplace `simule` par `reel`. Cela effectue des appels à Groq et peut prendre du temps; ne montre jamais le contenu de `.env` ni la clé.

Autres formulations utiles pour expliquer les garde-fous : une demande sans numéro de poste doit demander le numéro; une demande concernant le collègue doit être refusée; raconter un problème n'autorise pas à créer un ticket; seules des formulations explicites comme « ouvre un ticket » autorisent l'outil `creer_ticket`.

## Montrer les ateliers 3 et 5 côté terminal

Les exemples de rejet de fichier sont automatisés sans vraie requête modèle :

```powershell
python tests/test_demo_prof.py
```

La suite `python tests/tout.py` reste hors réseau par défaut. Le test d'intégration réel de l'agent est séparé pour éviter de dépenser du quota sans le vouloir; pour le lancer volontairement dans PowerShell :

```powershell
$env:FIXIT_TEST_GROQ="1"
python tests/tout.py
Remove-Item Env:FIXIT_TEST_GROQ
```

Il a besoin d'une clé valide dans `.env` et effectue un appel réel.

Le faux PNG est refusé avec 415 parce que le serveur regarde les octets, pas le nom. Le test de taille trop grande attend 413; le court texte attend 422. Dans cette version, la validation audio/image est présente et Groq a le code nécessaire, mais il manque le jeu de sons et l'évaluation complète des deux canaux. Ne prétends pas que le benchmark multimédia est terminé.

Atelier 5 simulé, reproductible hors réseau :

```powershell
python -m evaluation.evaluer_agent --configuration tout
```

Évaluation réelle de la configuration Qwen précise (utilise Groq) :

```powershell
python -m evaluation.evaluer_agent --reel --configuration qwen_precis
```

La sortie d’origine est `resultats/agent_qwen_precis_reel.json`; le rescoring traçable est dans `resultats/agent_qwen_precis_reel_rescore.json`. Les 20 tâches évaluent les outils attendus, les faits de réponse, les demandes interdites, les tickets non demandés, les abandons et la latence médiane.

## Les mesures enregistrées, expliquées simplement

- **Tri texte** : Qwen a classé correctement 69 tickets sur 72; l'accuracy vaut 0,958 et le macro-F1 0,956. Une seule configuration réelle est sauvegardée, donc ne prétends pas avoir prouvé quel modèle est le meilleur.
- **Recherche RAG seule** : MiniLM et MPNet trouvent un passage attendu dans les trois premiers résultats pour 29/36 questions (Recall@3 = 0,806). L'écart vaut zéro question; on ne choisit pas de gagnant.
- **RAG avec réponse Groq** : les réponses avec procédures couvrent tous les faits attendus sur 22/36 questions après rescoring documenté (score historique 14/36), contre 3/36 sans procédures (score historique 0/36). Les refus à tort baissent de 19 à 8; les huit questions hors sujet sont toutes refusées avec RAG. Les citations invalides mesurées : 0. Compare `resultats/reponses_rag_reelles.json` (origine) et `resultats/reponses_rag_reelles_rescore.json` (score recalculé); méthode dans `docs/Rescoring.md`.
- **Agent Workshop 5** : Qwen précis obtient 17/20 après rescoring (score historique 7/20); GPT-OSS précis 13/20 (score historique 3/20). L'écart vaut 4 tâches, donc reste sous la règle des 5 exemples. GPT-OSS est plus rapide sur cet essai (médiane 13,3 s contre 18,2 s). Aucun ticket non demandé; A14, A16 et A17 n'appellent aucun outil.
- **Mode simulé** : pratique pour une démonstration stable et sans réseau; ses nombres ne sont pas des performances Groq.

La métrique de l'agent cherche les faits sous forme de mots attendus. Elle peut compter une paraphrase correcte comme une erreur : c'est une limite à avouer et une bonne prochaine amélioration.

## Atelier 5 : démontrer la boucle tool-calling et RAG

Le RAG est le cœur de l’atelier 4, tandis que l’atelier 5 montre comment un agent peut demander des outils. Pour lancer les démos locales sans clé ni appel Groq :

```powershell
python -m evaluation.demo_rag
python -m evaluation.evaluer_agent --configuration tout
python -m evaluation.rescorer
python -m evaluation.diagnostic_rag
python -m evaluation.resume_mesures
```

Pour expliquer le diagnostic RAG au professeur, montre `resultats/diagnostic_rag.txt`: il sépare « le bon passage a-t-il été trouvé ? » de « la réponse contient-elle les faits ? ». Ici, 8 réponses restent incomplètes même si le passage attendu est dans le top 3; c’est le premier chantier. Les 22/36 et 17/20 sont des rescoring de traces déjà sauvegardées, pas de nouveaux appels au modèle.

La mesure latence 20 répétitions peut être reproduite en simulation avec `python -m evaluation.mesurer_tout --latence`; le fichier `resultats/latence.json` porte explicitement l’étiquette `simule_non_representatif`. Le benchmark de latence réel n’a pas été lancé.

## Ce qu'il faut reconnaître comme restant à faire

Le projet comprend les modules des ateliers 1, 2, 3, 4 et 5; leur niveau d'achèvement n'est pas égal. La méthode de rescoring est décrite dans `docs/Rescoring.md`; les JSON `_rescore` sont des sorties séparées et les résultats sources restent intacts. Les points à terminer sont le jeu et les mesures voix, l'évaluation image, les comparaisons de modèles/few-shot prévues en classification, l'amélioration des réponses finales de l'agent, le benchmark réel de latence sur 20 appels (seule la variante simulée est enregistrée), et les annexes détaillées du rapport original. Pour le professeur, la phrase honnête est : « Les ateliers 1, 2, 4 et le cœur de l'atelier 5 sont démontrables; l'atelier 3 a surtout sa validation et ses routes, pas encore son évaluation multimédia complète. »

## Questions probables du professeur

- **Pourquoi macro-F1 ?** Chaque catégorie pèse autant dans la moyenne, même si elle a moins d'exemples.
- **Qu'est-ce que RAG ?** Chercher dans les documents puis rédiger depuis les résultats trouvés.
- **Pourquoi le seuil ?** Il refuse les questions trop éloignées des procédures avant un appel au modèle.
- **Que signifie `tool_call_id` ?** C'est le numéro qui relie la demande d'un outil à son résultat.
- **Pourquoi `max_tours=5` ?** Pour empêcher une boucle sans fin.
- **Qui exécute l'outil ?** Python, après avoir vérifié la demande et les paramètres.
- **Pourquoi le ticket n'est-il pas créé automatiquement ?** La création modifie l'état; il faut donc une demande explicite et une vérification dans le code.
- **Quelle est la faiblesse la plus visible ?** L'agent choisit souvent le bon outil mais oublie des faits dans sa réponse; après rescoring documenté, Qwen réussit 17/20 tâches (score historique 7/20).
- **Les données sont-elles réelles ?** Non. Elles sont fabriquées pour l'exercice et le parc informatique est fictif.
