"""Fournisseurs de modèle simulé et Groq derrière une interface commune."""
import base64, json, re, time
from pathlib import Path
from app import config
from app.classifieur import classer as classer_local

CONSIGNE_TRI = """Classe l'incident dans exactement une catégorie parmi reseau, materiel, logiciel, acces_securite. Retiens l'intention principale. Réponds en JSON avec le champ categorie."""

class Fournisseur:
    """Interface simple des opérations utilisées par les routes."""
    def classer(self, texte): raise NotImplementedError
    def transcrire(self, contenu, nom): raise NotImplementedError
    def classer_image(self, contenu, mime): raise NotImplementedError

class FournisseurSimule(Fournisseur):
    """Utilise des règles locales déterministes sans réseau."""
    def classer(self, texte): return classer_local(texte)
    def transcrire(self, contenu, nom): return ""
    def classer_image(self, contenu, mime): return "invalide"

class FournisseurGroq(Fournisseur):
    """Envoie les tâches au service Groq à température nulle."""
    def __init__(self):
        from groq import Groq
        if not config.CLE_GROQ:
            raise RuntimeError("GROQ_API_KEY absent du fichier .env")
        self.client = Groq(api_key=config.CLE_GROQ)

    def _chat_json(self, messages, modele=None):
        """Effectue une requête JSON et réessaie une fois après quota."""
        from groq import RateLimitError
        for tentative in range(2):
            try:
                return self.client.chat.completions.create(model=modele or config.MODELE_TEXTE, temperature=0.0, response_format={"type":"json_object"}, messages=messages)
            except RateLimitError:
                if tentative:
                    raise
                time.sleep(2.1)

    def classer(self, texte):
        """Récupère et valide la catégorie JSON proposée par le modèle."""
        rep = self._chat_json([{"role":"system","content":CONSIGNE_TRI},{"role":"user","content":texte}])
        try:
            cat=json.loads(rep.choices[0].message.content).get("categorie", "")
            return cat.strip().lower() if cat.strip().lower() in ("reseau","materiel","logiciel","acces_securite") else "invalide"
        except (ValueError, AttributeError, TypeError): return "invalide"

    def transcrire(self, contenu, nom):
        """Transcrit un fichier audio reçu en mémoire avec Whisper."""
        reponse=self.client.audio.transcriptions.create(file=(nom,contenu), model=config.MODELE_WHISPER, temperature=0.0, language="fr")
        return reponse.text.strip()

    def classer_image(self, contenu, mime):
        """Envoie une image encodée en data URL et valide la catégorie."""
        data=base64.b64encode(contenu).decode("ascii")
        consigne=CONSIGNE_TRI+" Une erreur technique visible l'emporte sur les autres indices."
        rep=self._chat_json([{"role":"user","content":[{"type":"text","text":consigne},{"type":"image_url","image_url":{"url":f"data:{mime};base64,{data}"}}]}])
        try:
            cat=json.loads(rep.choices[0].message.content).get("categorie", "").strip().lower()
            return cat if cat in ("reseau","materiel","logiciel","acces_securite") else "invalide"
        except (ValueError, AttributeError, TypeError): return "invalide"

def obtenir_fournisseur():
    """Construit le fournisseur explicitement demandé par la configuration."""
    if config.MODE == "reel": return FournisseurGroq()
    return FournisseurSimule()
