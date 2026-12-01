"""Évalue le WER et le tri après Whisper à partir des voix générées localement."""
import argparse
import csv
import json
import statistics
import time
from pathlib import Path

from app import config
from app.fournisseurs import FournisseurGroq
from evaluation.metriques import accuracy, f1_macro, scores_par_classe
from evaluation.wer import calculer


RACINE = Path(__file__).resolve().parents[1]
CATEGORIES = ["reseau", "materiel", "logiciel", "acces_securite"]


def mesurer():
    """Transcrit chaque voix, met le texte en cache, calcule WER et macro-F1."""
    if not config.CLE_GROQ:
        raise SystemExit("GROQ_API_KEY est absent du .env; aucune transcription n'a été envoyée.")
    with (RACINE / "data/messages.csv").open(encoding="utf-8-sig", newline="") as fichier:
        lignes = list(csv.DictReader(fichier))
    if len(lignes) != 20:
        raise SystemExit(f"20 messages annotés attendus, {len(lignes)} trouvés.")
    fournisseur = FournisseurGroq()
    cache = RACINE / "data/transcriptions"
    cache.mkdir(parents=True, exist_ok=True)
    traces = []
    for numero, ligne in enumerate(lignes, start=1):
        chemin_audio = (RACINE / ligne["fichier"]).resolve()
        if not ligne["fichier"] or not chemin_audio.is_file():
            raise SystemExit(f"Fichier absent pour {ligne['id']}; lancer d'abord python -m evaluation.generer_voix")
        chemin_cache = cache / f"{ligne['id']}.json"
        debut = time.perf_counter()
        if chemin_cache.exists():
            transcription = json.loads(chemin_cache.read_text(encoding="utf-8"))["transcription"]
            source_cache = True
        else:
            transcription = fournisseur.transcrire(chemin_audio.read_bytes(), chemin_audio.name)
            chemin_cache.write_text(json.dumps({"id": ligne["id"], "fichier": ligne["fichier"],
                                               "transcription": transcription}, ensure_ascii=False, indent=2),
                                    encoding="utf-8")
            source_cache = False
            time.sleep(3.5)
        duree_asr = time.perf_counter() - debut
        mesure_wer = calculer(ligne["texte_oral"], transcription)
        prediction = fournisseur.classer(transcription)
        duree_total = time.perf_counter() - debut
        traces.append({"id": ligne["id"], "reference": ligne["texte_oral"],
                       "transcription": transcription, "wer": mesure_wer["wer"],
                       "substitutions": mesure_wer["substitutions"],
                       "suppressions": mesure_wer["suppressions"],
                       "insertions": mesure_wer["insertions"],
                       "vrai": ligne["categorie"], "predit": prediction,
                       "cache_utilise": source_cache,
                       "latence_transcription_s": duree_asr,
                       "latence_chaine_s": duree_total})
        print(f"[{numero}/20] {ligne['id']}: WER={mesure_wer['wer']:.3f}, vrai={ligne['categorie']}, prédit={prediction}")
        time.sleep(2.1)
    vrais = [trace["vrai"] for trace in traces]
    predits = [trace["predit"] for trace in traces]
    latences = [trace["latence_chaine_s"] for trace in traces]
    resultat = {"mode": "reel_groq_whisper", "modele_whisper": config.MODELE_WHISPER,
                "modele_tri": config.MODELE_TEXTE, "n": len(traces),
                "wer_moyen": statistics.mean(trace["wer"] for trace in traces),
                "accuracy_tri": accuracy(vrais, predits),
                "macro_f1_tri": f1_macro(scores_par_classe(vrais, predits, CATEGORIES)),
                "latence_chaine_min_s": min(latences),
                "latence_chaine_mediane_s": statistics.median(latences),
                "latence_chaine_max_s": max(latences), "traces": traces}
    sortie = RACINE / "resultats/voix_reel.json"
    sortie.write_text(json.dumps(resultat, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Résultat sauvegardé : {sortie.relative_to(RACINE)}")
    print(json.dumps({cle: resultat[cle] for cle in ("wer_moyen", "accuracy_tri", "macro_f1_tri",
                                                      "latence_chaine_min_s", "latence_chaine_mediane_s",
                                                      "latence_chaine_max_s")}, ensure_ascii=False, indent=2))
    return resultat


def main():
    """Exige l'option réelle, car Whisper et le classifieur consomment du quota."""
    analyseur = argparse.ArgumentParser()
    analyseur.add_argument("--reel", action="store_true", help="Appelle Whisper et Groq pour les vingt voix")
    arguments = analyseur.parse_args()
    if not arguments.reel:
        raise SystemExit("Mesure réelle uniquement. Après génération locale et configuration de .env: python -m evaluation.evaluer_voix --reel")
    mesurer()


if __name__ == "__main__":
    main()
