"""Agent simulé minimal qui applique explicitement les demandes simples."""
import re
from app.outils import executer_outil

def executer_agent(demande, modele=None, schemas=None, max_tours=5):
    """Détecte un outil simple puis délègue l'exécution au code local."""
    poste = re.search(r"PC\d{4}", demande)
    if poste and any(m in demande.lower() for m in ("consulte", "fiche", "poste")):
        resultat = executer_outil("consulter_poste", {"numero_poste": poste.group()}, demande)
        return {"reponse": str(resultat), "appels": [{"outil": "consulter_poste", "resultat": resultat}], "tours": 1, "abandon": False}
    return {"reponse": "Pouvez-vous préciser le numéro de poste ou la demande ?", "appels": [], "tours": 1, "abandon": False}
