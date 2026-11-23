"""Tri déterministe de démonstration; aucun score réel de modèle n'en découle."""
import re

CATEGORIES = ["reseau", "materiel", "logiciel", "acces_securite"]
MOTS = {
    "reseau": ("wifi", "wi-fi", "vpn", "internet", "dns", "réseau", "reseau", "connexion"),
    "materiel": ("écran", "ecran", "clavier", "imprimante", "batterie", "ordinateur", "poste"),
    "logiciel": ("application", "logiciel", "plante", "erreur", "mise à jour", "installation", "windows"),
    "acces_securite": ("mot de passe", "compte", "verrouillé", "verrouille", "hameçonnage", "virus", "ransomware", "piraté", "pirate"),
}

def classer(texte, modele=None, consigne=None, temperature=0.0):
    """Choisit la catégorie la plus évoquée par les mots-clés locaux.
    En cas d'égalité ou d'absence d'indice, renvoie invalide pour revue humaine.
    """
    texte = texte.lower()
    scores = {c: sum(1 for mot in mots if mot in texte) for c, mots in MOTS.items()}
    meilleur = max(scores.values())
    candidats = [c for c, score in scores.items() if score == meilleur and score > 0]
    return candidats[0] if len(candidats) == 1 else "invalide"
