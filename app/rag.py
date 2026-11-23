"""Recherche RAG locale, calibrage du refus et réponse avec sources."""
import csv, json
from pathlib import Path
from app.embeddings import encoder
from app.recherche import chercher
from app import config

RACINE = Path(__file__).resolve().parents[1]
SEUILS = [round(0.20 + i * 0.05, 2) for i in range(11)]
_instance = None

def lire_csv(chemin):
    """Lit un fichier CSV de données avec encodage UTF-8."""
    chemin = Path(chemin)
    if not chemin.is_absolute():
        chemin = RACINE / chemin
    with chemin.open(encoding="utf-8-sig", newline="") as fichier:
        return list(csv.DictReader(fichier))

def choisir_seuil(scores, repondables):
    """Choisit le seuil le plus élevé qui ne refuse aucune question connue.
    Parmi les seuils sûrs, il maximise les refus corrects des questions inconnues.
    """
    tableau = []
    for seuil in SEUILS:
        refus = [sous_seuil(score, seuil) for score in scores]
        refus_tort = sum(refuse and bool(ok) for refuse, ok in zip(refus, repondables))
        refus_correct = sum(refuse and not bool(ok) for refuse, ok in zip(refus, repondables))
        tableau.append({"seuil": seuil, "refus_a_tort": refus_tort, "refus_corrects": refus_correct})
    admissibles = [ligne for ligne in tableau if ligne["refus_a_tort"] == 0]
    retenu = max(admissibles, key=lambda ligne: (ligne["refus_corrects"], ligne["seuil"])) if admissibles else tableau[0]
    return retenu["seuil"], tableau

def sous_seuil(score, seuil):
    """Refuse les scores sous ou à la limite après arrondi à deux décimales.
    L'arrondi évite qu'un score presque égal au seuil passe par bruit numérique.
    """
    return round(float(score), 2) <= round(float(seuil), 2)

class IndexRAG:
    """Prépare les passages et leur index vectoriel une seule fois."""
    def __init__(self):
        self.passages = lire_csv(RACINE / "data/passages.csv")
        textes = [f"{p['titre']} {p['texte']}" for p in self.passages]
        self.vecteurs = encoder(textes, config.MODELE_EMBEDDING)
        calibration = lire_csv(RACINE / "data/questions_calibration.csv")
        vecteurs_questions = encoder([r["question"] for r in calibration], config.MODELE_EMBEDDING)
        scores = []
        for vecteur in vecteurs_questions:
            _, notes = chercher(vecteur, self.vecteurs, k=1)
            scores.append(float(notes[0]))
        labels = [r["repondable"] == "1" for r in calibration]
        self.seuil, self.tableau_seuil = choisir_seuil(scores, labels)

    def chercher(self, question, k=3):
        """Recherche les passages proches et retourne leurs scores cosinus."""
        vecteur = encoder([question], config.MODELE_EMBEDDING)[0]
        positions, scores = chercher(vecteur, self.vecteurs, k)
        return [(self.passages[i], float(score)) for i, score in zip(positions, scores)]

def obtenir_index():
    """Renvoie l'index partagé; le modèle se charge au premier appel seulement."""
    global _instance
    if _instance is None:
        _instance = IndexRAG()
    return _instance

def repondre(question, mode="simule"):
    """Refuse sous le seuil avant tout LLM; sinon répond avec les passages trouvés."""
    index = obtenir_index()
    trouves = index.chercher(question, k=3)
    score_top = trouves[0][1] if trouves else -1.0
    if sous_seuil(score_top, index.seuil):
        return {"reponse": "Information insuffisante.", "sources": [], "suffisant": False,
                "statut": "revue_humaine", "score_top1": score_top, "seuil": index.seuil,
                "sources_invalides": 0, "passages": [], "appel_llm": False}
    passages = [p for p, _ in trouves]
    if mode == "reel":
        from app.fournisseurs import obtenir_fournisseur
        generation = obtenir_fournisseur().repondre_rag(question, passages)
        ids_valides = {p["id"] for p in passages}
        sources = generation.get("sources", [])
        invalides = sum(s not in ids_valides for s in sources) if isinstance(sources, list) else 1
        if (invalides or not generation.get("suffisant") or not sources
                or not generation.get("reponse")):
            generation = {"reponse": "Information insuffisante.", "sources": [], "suffisant": False}
            statut = "revue_humaine"
        else:
            generation["sources"] = sources
            statut = "traite"
        return {**generation, "statut": statut, "score_top1": score_top, "seuil": index.seuil,
                "sources_invalides": invalides, "passages": passages, "appel_llm": True}
    passage = passages[0]
    return {"reponse": passage["texte"], "sources": [passage["id"]], "suffisant": True,
            "statut": "traite", "score_top1": score_top, "seuil": index.seuil,
            "sources_invalides": 0, "passages": passages, "appel_llm": False}
