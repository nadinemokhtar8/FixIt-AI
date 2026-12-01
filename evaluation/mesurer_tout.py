"""Résumé de démonstration en mode simulé et évaluation réelle du classificateur Groq."""
import argparse, csv, json, statistics, time
from pathlib import Path
from app.classifieur import classer
from evaluation.metriques import accuracy, scores_par_classe, f1_macro

CATEGORIES = ["reseau", "materiel", "logiciel", "acces_securite"]

def csv_dict(chemin):
    """Lit un CSV UTF-8 avec son en-tête."""
    with chemin.open(encoding="utf-8", newline="") as fichier:
        yield from csv.DictReader(fichier)

def mesurer_simule():
    """Écrit les métriques locales et avertit explicitement sur leur nature."""
    print("MODE SIMULÉ — chiffres non représentatifs d'un vrai modèle")
    lignes = list(csv_dict(Path("data/tickets.csv")))
    vrais = [x["categorie"] for x in lignes]
    predits = [classer(x["texte"]) for x in lignes]
    scores = scores_par_classe(vrais, predits, CATEGORIES)
    resultat = {"mode": "simule", "n": len(vrais), "accuracy": accuracy(vrais, predits), "macro_f1": f1_macro(scores), "scores": scores}
    Path("resultats").mkdir(exist_ok=True)
    Path("resultats/classification_simule.json").write_text(json.dumps(resultat, ensure_ascii=False, indent=2), encoding="utf-8")
    sortie = "MODE SIMULÉ — chiffres non représentatifs d'un vrai modèle\n" + json.dumps(resultat, ensure_ascii=False, indent=2)
    Path("resultats/sortie_mesures.txt").write_text(sortie, encoding="utf-8")
    print(sortie)

def mesurer_reel(modele):
    """Appelle le classificateur Groq sur les 72 tickets et calcule les métriques réelles."""
    from app import config
    from app.fournisseurs import FournisseurGroq
    from groq import RateLimitError
    if not config.CLE_GROQ:
        raise SystemExit("GROQ_API_KEY est absent du .env")
    config.MODELE_TEXTE = modele
    fournisseur = FournisseurGroq()
    lignes = list(csv_dict(Path("data/tickets.csv")))
    vrais, predits = [], []
    print(f"Évaluation réelle Groq — {len(lignes)} tickets — modèle {modele}")
    for i, ligne in enumerate(lignes):
        for tentative in range(3):
            try:
                cat = fournisseur.classer(ligne["texte"])
                break
            except RateLimitError:
                print(f"  Quota atteint ticket {i+1}, attente 15 s…")
                time.sleep(15)
            except Exception as exc:
                print(f"  Erreur ticket {i+1} tentative {tentative+1}: {exc}")
                time.sleep(5)
        else:
            cat = "invalide"
        vrais.append(ligne["categorie"])
        predits.append(cat)
        print(f"  [{i+1}/{len(lignes)}] vrai={ligne['categorie']} prédit={cat}")
        time.sleep(1.0)   # ~60 appels/min max pour rester sous le quota
    scores = scores_par_classe(vrais, predits, CATEGORIES)
    resultat = {
        "mode": "reel", "modele": modele, "n": len(vrais),
        "accuracy": accuracy(vrais, predits),
        "macro_f1": f1_macro(scores),
        "scores": scores,
        "invalides": sum(p == "invalide" for p in predits),
    }
    Path("resultats").mkdir(exist_ok=True)
    Path("resultats/classification_reel.json").write_text(json.dumps(resultat, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nRésultat sauvegardé dans resultats/classification_reel.json")
    print(json.dumps(resultat, ensure_ascii=False, indent=2))
    return resultat

def mesurer_latence(repetitions=20):
    """Mesure min, médiane et max du classificateur sur vingt appels contrôlés."""
    from app import config
    durees=[]
    if config.CLE_GROQ:
        from app.fournisseurs import FournisseurGroq
        fournisseur=FournisseurGroq()
        mode="reel_groq"
        appel=lambda texte: fournisseur.classer(texte)
        print("MESURE RÉELLE Groq — 20 appels; aucun appel n'est lancé sans clé.")
    else:
        from app.fournisseurs import FournisseurSimule
        fournisseur=FournisseurSimule()
        mode="simule_non_representatif"
        appel=lambda texte: fournisseur.classer(texte)
        print("MODE SIMULÉ — latences locales, non représentatives d'un modèle Groq.")
    texte="Le Wi-Fi du bureau se déconnecte sans arrêt depuis ce matin."
    for numero in range(repetitions):
        debut=time.perf_counter()
        prediction=appel(texte)
        durees.append(time.perf_counter()-debut)
        if config.CLE_GROQ and numero+1 < repetitions:
            time.sleep(2.1)
        print(f"  appel {numero+1}/{repetitions}: catégorie={prediction}, durée={durees[-1]:.4f} s")
    resultat={"mode":mode,"n":repetitions,"min_s":min(durees),
              "mediane_s":statistics.median(durees),"max_s":max(durees),"durees_s":durees}
    Path("resultats").mkdir(exist_ok=True)
    Path("resultats/latence.json").write_text(json.dumps(resultat,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(resultat,ensure_ascii=False,indent=2))
    return resultat

def main():
    """Lance l'évaluation simulée ou réelle selon le mode demandé."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--simule", action="store_true")
    parser.add_argument("--reel", action="store_true")
    parser.add_argument("--latence", action="store_true", help="Mesure 20 latences; réel si une clé existe")
    parser.add_argument("--modele", default="qwen/qwen3.8-27b")
    args = parser.parse_args()
    if args.latence:
        mesurer_latence(20)
    elif args.reel:
        mesurer_reel(args.modele)
    else:
        mesurer_simule()

if __name__ == "__main__":
    main()
