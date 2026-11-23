"""Évalue la recherche RAG seule et le seuil sur le jeu annoté."""
import argparse, json
from pathlib import Path
from app.rag import obtenir_index, lire_csv, sous_seuil
from evaluation.metriques import recall_at_k, mrr

def main():
    """Mesure Recall@k, MRR et refus sans évaluer ni inventer une génération LLM."""
    analyseur = argparse.ArgumentParser()
    analyseur.add_argument("--modele", choices=["minilm", "mpnet"], default="minilm")
    options = analyseur.parse_args()
    from app import config
    config.MODELE_EMBEDDING = options.modele
    index = obtenir_index()
    questions = lire_csv("data/questions.csv")
    attendus, trouves, scores, repondables = [], [], [], []
    for ligne in questions:
        resultat = index.chercher(ligne["question"], 5)
        ids = [passage["id"] for passage, _ in resultat]
        attendus.append([x for x in ligne["passages_attendus"].split(";") if x])
        trouves.append(ids)
        scores.append(resultat[0][1] if resultat else -1.0)
        repondables.append(ligne["repondable"] == "1")
    seuil = index.seuil
    refus = [sous_seuil(score, seuil) for score in scores]
    refus_tort = sum(refuse and ok for refuse, ok in zip(refus, repondables))
    refus_corrects = sum(refuse and not ok for refuse, ok in zip(refus, repondables))
    positifs = [(a, t) for a, t, ok in zip(attendus, trouves, repondables) if ok]
    attendus_positifs = [a for a, _ in positifs]
    trouves_positifs = [t for _, t in positifs]
    resultat = {
        "nature": "mesure locale FastEmbed; aucune génération LLM mesurée",
        "modele_embedding": options.modele,
        "dimensions": len(index.vecteurs[0]),
        "questions": len(questions), "repondables": sum(repondables), "hors_base": len(questions)-sum(repondables),
        "seuil_calibre_sur_questions_separees": seuil,
        "refus_repondables_a_tort": refus_tort, "refus_hors_base_corrects": refus_corrects,
        "questions_repondables_refusees": [q["id"] for q, ok, refuse in zip(questions,repondables,refus) if ok and refuse],
        "questions_hors_base_acceptees": [q["id"] for q, ok, refuse in zip(questions,repondables,refus) if not ok and not refuse],
        "recall_denominator": len(attendus_positifs),
        "recall_at_1": recall_at_k(attendus_positifs, trouves_positifs, 1),
        "recall_at_3": recall_at_k(attendus_positifs, trouves_positifs, 3),
        "recall_at_5": recall_at_k(attendus_positifs, trouves_positifs, 5), "mrr": mrr(attendus_positifs, trouves_positifs),
        "erreurs_recherche_top3": [{"id": q["id"], "attendu": a, "trouves": t[:3]} for q,a,t in zip(questions,attendus,trouves) if a and not set(a)&set(t[:3])],
        "balayage_calibration": index.tableau_seuil,
    }
    Path("resultats").mkdir(exist_ok=True)
    chemin_resultat = Path(f"resultats/rag_{options.modele}.json")
    chemin_resultat.write_text(json.dumps(resultat,ensure_ascii=False,indent=2),encoding="utf-8")
    if options.modele == "minilm":
        Path("resultats/rag.json").write_text(json.dumps(resultat,ensure_ascii=False,indent=2),encoding="utf-8")
    print("MESURE FASTEMBED LOCALE — cela ne mesure pas un LLM générateur")
    print(json.dumps(resultat,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
