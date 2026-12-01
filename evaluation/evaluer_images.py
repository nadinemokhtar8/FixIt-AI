"""Évalue les captures synthétiques avec Groq quand l'étudiante le demande."""
import argparse
import csv
import json
import mimetypes
import time
from pathlib import Path

from app import config
from app.fournisseurs import FournisseurGroq
from app.validation_fichiers import valider
from evaluation.metriques import accuracy, f1_macro, scores_par_classe


RACINE = Path(__file__).resolve().parents[1]
CATEGORIES = ["reseau", "materiel", "logiciel", "acces_securite"]


def mesurer():
    """Valide puis classe les vingt images et sauvegarde prédictions et métriques."""
    if not config.CLE_GROQ:
        raise SystemExit("GROQ_API_KEY est absent du .env; aucune image n'a été envoyée.")
    with (RACINE / "data/images.csv").open(encoding="utf-8-sig", newline="") as fichier:
        lignes = list(csv.DictReader(fichier))
    if len(lignes) != 20:
        raise SystemExit(f"20 captures annotées attendues, {len(lignes)} trouvées.")
    fournisseur = FournisseurGroq()
    traces = []
    for numero, ligne in enumerate(lignes, start=1):
        chemin = (RACINE / ligne["fichier"]).resolve()
        contenu = chemin.read_bytes()
        mime = mimetypes.guess_type(chemin.name)[0] or "application/octet-stream"
        code = valider(contenu, "image/", 4 * 1024 * 1024)
        if code != 200:
            raise SystemExit(f"{ligne['id']} refusée par validation locale: HTTP {code}")
        debut = time.perf_counter()
        prediction = fournisseur.classer_image(contenu, mime)
        duree = time.perf_counter() - debut
        traces.append({"id": ligne["id"], "vrai": ligne["categorie"],
                       "predit": prediction, "duree_s": duree})
        print(f"[{numero}/20] {ligne['id']}: vrai={ligne['categorie']} prédit={prediction} ({duree:.2f}s)")
        if numero < len(lignes):
            time.sleep(16)
    vrais = [ligne["vrai"] for ligne in traces]
    predits = [ligne["predit"] for ligne in traces]
    scores = scores_par_classe(vrais, predits, CATEGORIES)
    resultat = {"mode": "reel_groq", "modele": config.MODELE_TEXTE, "n": len(traces),
                "accuracy": accuracy(vrais, predits), "macro_f1": f1_macro(scores),
                "scores": scores, "traces": traces}
    sortie = RACINE / "resultats/images_reel.json"
    sortie.write_text(json.dumps(resultat, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Résultat sauvegardé : {sortie.relative_to(RACINE)}")
    print(json.dumps({k: resultat[k] for k in ("accuracy", "macro_f1", "n")}, ensure_ascii=False))
    return resultat


def main():
    """Exige une option explicite pour éviter tout appel image involontaire."""
    analyseur = argparse.ArgumentParser()
    analyseur.add_argument("--reel", action="store_true", help="Envoie les images annotées à Groq")
    arguments = analyseur.parse_args()
    if not arguments.reel:
        raise SystemExit("Mesure réelle uniquement. Après configuration de .env: python -m evaluation.evaluer_images --reel")
    mesurer()


if __name__ == "__main__":
    main()
