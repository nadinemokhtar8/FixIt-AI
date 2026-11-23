"""Routes HTTP FastAPI du prototype FixIT AI."""
from fastapi import FastAPI, UploadFile, File, HTTPException
from app.schemas import *
from app.classifieur import classer
from app.regles_metier import appliquer_regles
from app.validation_fichiers import valider
from app.agent import executer_agent
from app.fournisseurs import obtenir_fournisseur

app = FastAPI(title="FixIT AI", description="Prototype pédagogique en mode simulé par défaut", version="1.0")

@app.get("/sante")
def sante():
    """Expose le mode de fonctionnement sans révéler de secret."""
    return {"etat": "ok", "mode": "simule"}

@app.post("/incident", response_model=IncidentSortie)
def incident(entree: IncidentEntree):
    """Classe un ticket puis applique les règles métier de gravité."""
    fournisseur = obtenir_fournisseur()
    categorie = fournisseur.classer(entree.texte)
    gravite, statut, regle, raison = appliquer_regles(entree.texte, categorie)
    return IncidentSortie(categorie=categorie if categorie != "invalide" else None, gravite=gravite, statut=statut, regle_appliquee=regle, raison=raison, mode="reel" if fournisseur.__class__.__name__ == "FournisseurGroq" else "simule")

@app.post("/incident/audio")
def incident_audio(fichier: UploadFile = File(...)):
    """Valide l'entête audio; la transcription simulée n'est pas un ASR."""
    contenu = fichier.file.read()
    code = valider(contenu, "audio/", 25 * 1024 * 1024)
    if code != 200:
        raise HTTPException(status_code=code, detail="Fichier audio invalide ou non pris en charge")
    fournisseur = obtenir_fournisseur()
    if fournisseur.__class__.__name__ == "FournisseurSimule":
        return {"transcription": "", "categorie": None, "statut": "revue_humaine", "mode": "simule"}
    texte = fournisseur.transcrire(contenu, fichier.filename or "audio.bin")
    categorie = fournisseur.classer(texte)
    gravite, statut, regle, raison = appliquer_regles(texte, categorie)
    return {"transcription": texte, "categorie": categorie if categorie != "invalide" else None, "gravite": gravite, "statut": statut, "raison": raison, "mode": "reel"}

@app.post("/incident/image")
def incident_image(fichier: UploadFile = File(...)):
    """Valide le contenu image; la vision est signalée comme non simulée."""
    contenu = fichier.file.read()
    code = valider(contenu, "image/", 4 * 1024 * 1024)
    if code != 200:
        raise HTTPException(status_code=code, detail="Image invalide ou non prise en charge")
    fournisseur = obtenir_fournisseur()
    if fournisseur.__class__.__name__ == "FournisseurSimule":
        return {"categorie": None, "statut": "revue_humaine", "raison": "Vision indisponible en mode simulé", "mode": "simule"}
    mime = "image/png" if contenu.startswith(b"\x89PNG\r\n\x1a\n") else "image/jpeg"
    categorie = fournisseur.classer_image(contenu, mime)
    gravite, statut, regle, raison = appliquer_regles("image reçue", categorie)
    return {"categorie": categorie if categorie != "invalide" else None, "statut": statut, "raison": raison, "mode": "reel"}

@app.post("/question", response_model=ReponseRAG)
def question(entree: QuestionEntree):
    """Recherche rudimentaire par mots-clés dans les procédures locales."""
    texte = entree.question.lower()
    correspondance = "garantie de 36 mois" if "garantie" in texte else ("sauvegarde quotidienne à 02 h 00, conservée 30 jours" if "sauvegarde" in texte else "")
    if not correspondance:
        return ReponseRAG(reponse="Information insuffisante.", sources=[], suffisant=False, statut=Statut.revue_humaine)
    return ReponseRAG(reponse=correspondance, sources=["P06" if "garantie" in texte else "P08"], suffisant=True, statut=Statut.traite)

@app.post("/agent", response_model=AgentSortie)
def agent(entree: AgentEntree):
    """Répond à une demande en utilisant l'agent local déterministe."""
    return executer_agent(entree.demande)
