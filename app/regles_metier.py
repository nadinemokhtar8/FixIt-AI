"""Règles de gravité et de revue appliquées par le code."""
import re

CRITIQUES = ("ransomware", "rançon", "chiffrés", "piraté", "compromis", "fuite de données", "virus")

def appliquer_regles(texte, categorie):
    """Calcule gravité et statut sans déléguer cette décision au modèle.
    Renvoie gravité, statut, règle éventuelle et explication lisible.
    """
    bas = texte.lower()
    gravite = {"reseau": 3, "materiel": 2, "logiciel": 2, "acces_securite": 3}.get(categorie, 1)
    regle = None
    if any(mot in bas for mot in CRITIQUES):
        gravite, regle = 5, "R-CRITIQUE"
    elif any(mot in bas for mot in ("tout le monde", "tous les postes", "toute l'équipe", "production")):
        gravite = min(5, gravite + 1)
    if len(bas.split()) < 3:
        regle = regle or "R-COURT"
    if categorie == "invalide":
        regle = "R-INVALIDE"
    revue = gravite >= 4 or regle in ("R-CRITIQUE", "R-COURT", "R-INVALIDE")
    return gravite, "revue_humaine" if revue else "traite", regle, ("Validation humaine requise." if revue else "Incident trié automatiquement.")
