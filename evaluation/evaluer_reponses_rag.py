"""Compare les réponses avec procédures RAG et sans documents sur Groq."""
import argparse, json, time, statistics
from pathlib import Path
from app import config
from app.rag import repondre as repondre_rag, lire_csv
from app.fournisseurs import obtenir_fournisseur

def faits_couverts(texte, faits):
    """Vérifie manuellement que chaque fait attendu a une forme acceptée."""
    texte = texte.lower()
    elements = [x for x in faits.split(";") if x]
    return bool(elements) and all(any(variante.lower() in texte for variante in element.split("|")) for element in elements)

def mesurer(modele):
    """Mesure réponses, refus et citations; stocke chaque sortie brute."""
    config.MODE = "reel"
    config.MODELE_TEXTE = modele
    fournisseur = obtenir_fournisseur()
    questions = lire_csv("data/questions.csv")
    sorties = {"sans_rag": [], "avec_rag": []}
    for ligne in questions:
        debut = time.time()
        sans = fournisseur.repondre_sans_rag(ligne["question"])
        sorties["sans_rag"].append({"id":ligne["id"], **sans, "duree_s":time.time()-debut})
        debut = time.time()
        avec = repondre_rag(ligne["question"], mode="reel")
        sorties["avec_rag"].append({"id":ligne["id"], **avec, "duree_s":time.time()-debut})
    resultat = {"mode":"reel", "modele":modele, "n":len(questions), "sorties":sorties, "resume":{}}
    for nom, reponses in sorties.items():
        bons_faits = refus_faux = refus_corrects = sources_invalides = 0
        for ligne, rep in zip(questions, reponses):
            si_repondable = ligne["repondable"] == "1"
            if si_repondable and faits_couverts(rep["reponse"], ligne["faits_attendus"]): bons_faits += 1
            if si_repondable and not rep.get("suffisant"): refus_faux += 1
            if not si_repondable and not rep.get("suffisant"): refus_corrects += 1
            sources_permises = {p["id"] for p in rep.get("passages", [])}
            sources_invalides += rep.get("sources_invalides", sum(s not in sources_permises for s in rep.get("sources", [])))
        durees = [rep["duree_s"] for rep in reponses]
        resultat["resume"][nom] = {"faits_corrects_sur_36":bons_faits,"refus_a_tort_sur_36":refus_faux,
            "refus_corrects_sur_8":refus_corrects,"sources_invalides":sources_invalides,
            "latence_min_s":min(durees),"latence_mediane_s":statistics.median(durees),"latence_max_s":max(durees)}
    Path("resultats").mkdir(exist_ok=True)
    Path("resultats/reponses_rag_reelles.json").write_text(json.dumps(resultat,ensure_ascii=False,indent=2),encoding="utf-8")
    return resultat

def main():
    """Refuse le mode simulé pour éviter de fabriquer des scores de LLM."""
    parseur=argparse.ArgumentParser()
    parseur.add_argument("--reel", action="store_true")
    parseur.add_argument("--modele", default=config.MODELE_TEXTE)
    args=parseur.parse_args()
    if not args.reel:
        print("MODE SIMULÉ — aucun score de génération RAG ne sera inventé.")
        print("Après ajout de GROQ_API_KEY dans .env, lancer --reel pour mesurer.")
        return
    if not config.CLE_GROQ:
        raise SystemExit("GROQ_API_KEY est absent du .env")
    resultat=mesurer(args.modele)
    print(json.dumps(resultat["resume"],ensure_ascii=False,indent=2))

if __name__ == "__main__": main()
