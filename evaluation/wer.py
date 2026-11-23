"""Normalisation explicite du texte et calcul du WER."""
import re

def normaliser(texte):
    """Normalise la forme typographique sans supprimer les accents."""
    texte = texte.lower().replace("’", "'").replace("€", " euros ")
    texte = re.sub(r"['\-]", " ", texte)
    texte = re.sub(r"[^\w\s]", " ", texte)
    return " ".join(texte.split())

def calculer(reference, hypothese):
    """Calcule WER à partir de l'alignement jiwer des mots normalisés."""
    from jiwer import process_words
    r, h = normaliser(reference), normaliser(hypothese)
    mesure = process_words(r, h)
    return {"wer": mesure.wer, "substitutions": mesure.substitutions, "suppressions": mesure.deletions, "insertions": mesure.insertions, "mots_reference": len(r.split())}
