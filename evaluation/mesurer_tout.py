"""Résumé de démonstration en mode simulé; ne mesure aucun modèle distant."""
import argparse, json
from pathlib import Path
from app.classifieur import classer
from evaluation.metriques import accuracy, scores_par_classe, f1_macro

def main():
    """Écrit les métriques locales et avertit explicitement sur leur nature."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--simule", action="store_true")
    parser.add_argument("--reel", action="store_true")
    args = parser.parse_args()
    if args.reel:
        print("Mesures réelles non implémentées : aucune valeur réelle ne sera inventée.")
        print("À REMPLIR après configuration du fournisseur Groq et du script d'évaluation.")
        return
    print("MODE SIMULÉ — chiffres non représentatifs d'un vrai modèle")
    lignes = list(csv_dict(Path("data/tickets.csv")))
    vrais = [x["categorie"] for x in lignes]
    predits = [classer(x["texte"]) for x in lignes]
    scores = scores_par_classe(vrais, predits, ["reseau", "materiel", "logiciel", "acces_securite"])
    resultat = {"mode": "simule", "n": len(vrais), "accuracy": accuracy(vrais, predits), "macro_f1": f1_macro(scores), "scores": scores}
    Path("resultats").mkdir(exist_ok=True)
    Path("resultats/classification_simule.json").write_text(json.dumps(resultat, ensure_ascii=False, indent=2), encoding="utf-8")
    sortie = "MODE SIMULÉ — chiffres non représentatifs d'un vrai modèle\n" + json.dumps(resultat, ensure_ascii=False, indent=2)
    Path("resultats/sortie_mesures.txt").write_text(sortie, encoding="utf-8")
    print(sortie)

def csv_dict(chemin):
    """Lit un CSV UTF-8 avec son en-tête."""
    import csv
    with chemin.open(encoding="utf-8", newline="") as fichier:
        yield from csv.DictReader(fichier)

if __name__ == "__main__":
    main()
