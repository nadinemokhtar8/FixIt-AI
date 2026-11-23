"""Outils locaux de consultation et de création de tickets simulés."""
import json, re
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]

def consulter_poste(numero_poste):
    """Renvoie la fiche locale du poste demandé, si elle existe."""
    postes = json.loads((RACINE / "data/parc.json").read_text(encoding="utf-8"))
    return next((p for p in postes if p["numero_poste"] == numero_poste), {"erreur": "poste inconnu"})

def calculer_delai_sla(gravite, heures_ecoulees):
    """Compare les heures écoulées à l'objectif SLA de la gravité."""
    cibles = {5: 1, 4: 4, 3: 8, 2: 24, 1: 72}
    if gravite not in cibles or heures_ecoulees < 0:
        return {"erreur": "arguments hors limites"}
    reste = cibles[gravite] - heures_ecoulees
    return {"respecte": reste >= 0, "heures_restantes": max(0, reste), "heures_depassement": max(0, -reste)}

def verifier_garantie(numero_poste):
    """Applique la durée pédagogique de garantie de 36 mois."""
    poste = consulter_poste(numero_poste)
    return {"sous_garantie": poste.get("garantie", False), "duree_mois": 36}

def executer_outil(nom, arguments, demande=""):
    """Exécute un outil autorisé et bloque les créations non explicitement demandées."""
    if nom == "consulter_poste":
        numero = arguments.get("numero_poste", "")
        return consulter_poste(numero) if re.fullmatch(r"PC\d{4}", numero) else {"erreur": "format de poste invalide"}
    if nom == "verifier_garantie":
        return verifier_garantie(arguments.get("numero_poste", ""))
    if nom == "calculer_delai_sla":
        return calculer_delai_sla(int(arguments.get("gravite", 0)), int(arguments.get("heures_ecoulees", 0)))
    if nom == "creer_ticket":
        if not re.search(r"(ouvre|ouvrir|crée|creer|créer|enregistre).{0,30}ticket", demande.lower()):
            return {"erreur": "creation non demandee par l'utilisateur"}
        return {"ticket": "SIMULE-001", "cree": True}
    return {"erreur": "outil inconnu"}
