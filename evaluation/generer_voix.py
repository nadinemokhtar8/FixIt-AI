"""Génère localement les vingt fichiers audio annoncés dans messages.csv."""
import argparse
import csv
from pathlib import Path


RACINE = Path(__file__).resolve().parents[1]


def generer(moteur=None):
    """Crée des WAV avec pyttsx3 et consigne le fichier et la voix dans le CSV."""
    try:
        import pyttsx3
    except ImportError as erreur:
        raise SystemExit("Installer d'abord pyttsx3 : python -m pip install pyttsx3") from erreur
    chemin_csv = RACINE / "data/messages.csv"
    with chemin_csv.open(encoding="utf-8-sig", newline="") as fichier:
        lignes = list(csv.DictReader(fichier))
        colonnes = list(lignes[0])
    moteur_tts = pyttsx3.init(driverName=moteur) if moteur else pyttsx3.init()
    voix_disponibles = moteur_tts.getProperty("voices")
    if not voix_disponibles:
        raise SystemExit("Aucune voix TTS locale n'est installée sur ce poste.")
    dossier = RACINE / "data/voix"
    dossier.mkdir(parents=True, exist_ok=True)
    moteur_tts.setProperty("rate", 150)
    for position, ligne in enumerate(lignes):
        voix = voix_disponibles[position % min(2, len(voix_disponibles))]
        moteur_tts.setProperty("voice", voix.id)
        chemin = dossier / f"{ligne['id']}.wav"
        moteur_tts.save_to_file(ligne["texte_oral"], str(chemin))
        moteur_tts.runAndWait()
        ligne["fichier"] = chemin.relative_to(RACINE).as_posix()
        ligne["voix"] = getattr(voix, "name", voix.id)
        print(f"{ligne['id']}: {ligne['fichier']} ({ligne['voix']})")
    with chemin_csv.open("w", encoding="utf-8", newline="") as fichier:
        ecrivain = csv.DictWriter(fichier, fieldnames=colonnes, lineterminator="\n")
        ecrivain.writeheader()
        ecrivain.writerows(lignes)
    moteur_tts.stop()
    print(f"Génération locale terminée : {len(lignes)} fichiers WAV dans data/voix/.")


def main():
    """Expose le choix facultatif du moteur vocal local."""
    analyseur = argparse.ArgumentParser()
    analyseur.add_argument("--moteur", help="Moteur pyttsx3 local, par exemple sapi5 sous Windows")
    arguments = analyseur.parse_args()
    generer(arguments.moteur)


if __name__ == "__main__":
    main()
