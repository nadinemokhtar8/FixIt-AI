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
    def repondre_rag(self, question, passages): raise NotImplementedError

class FournisseurSimule(Fournisseur):
    """Utilise des règles locales déterministes sans réseau."""
    def classer(self, texte): return classer_local(texte)
    def transcrire(self, contenu, nom): return ""
    def classer_image(self, contenu, mime): return "invalide"
    def repondre_rag(self, question, passages):
        return {"reponse": passages[0]["texte"], "sources": [passages[0]["id"]], "suffisant": True}
    def completer_avec_outils(self, messages, schemas, modele=None):
        """Utilise le planificateur déterministe local de la boucle d'agent."""
        from app.agent import FournisseurAgentSimule
        return FournisseurAgentSimule().completer_avec_outils(messages, schemas, modele)

class FournisseurGroq(Fournisseur):
    """Envoie les tâches au service Groq à température nulle."""
    def __init__(self):
        from groq import Groq
        if not config.CLE_GROQ:
            raise RuntimeError("GROQ_API_KEY absent du fichier .env")
        self.client = Groq(api_key=config.CLE_GROQ)

    def _chat_json(self, messages, modele=None):
        """Effectue une requête JSON et réessaie une fois après quota ou erreur vide."""
        from groq import RateLimitError, BadRequestError
        for tentative in range(3):
            try:
                return self.client.chat.completions.create(model=modele or config.MODELE_TEXTE, temperature=0.0, response_format={"type":"json_object"}, messages=messages)
            except RateLimitError:
                if tentative >= 2:
                    raise
                time.sleep(2.1)
            except BadRequestError as exc:
                # Groq renvoie parfois une sortie vide; on réessaie une fois.
                if tentative >= 2:
                    raise
                print(f"  BadRequestError (_chat_json) tentative {tentative+1}: {exc}")
                time.sleep(5)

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

    def repondre_rag(self, question, passages):
        """Rédige à partir des seuls passages reçus et vérifie le JSON."""
        import time
        time.sleep(7.5)
        consigne = ("Réponds uniquement avec les informations des passages fournis. "
                    "Si elles ne suffisent pas, réponds Information insuffisante, sources=[] et suffisant=false. "
                    "Cite uniquement les identifiants présents. Réponds en JSON: reponse, sources, suffisant.")
        contenu = "\n".join(f"[{p['id']}] {p['texte']}" for p in passages)
        rep = self._chat_json([{"role":"system","content":consigne},
                               {"role":"user","content":f"Question: {question}\nPassages:\n{contenu}"}])
        try:
            objet = json.loads(rep.choices[0].message.content)
            if (not isinstance(objet.get("reponse"), str)
                    or not isinstance(objet.get("sources"), list)
                    or not all(isinstance(source, str) for source in objet["sources"])
                    or not isinstance(objet.get("suffisant"), bool)):
                raise ValueError("champs JSON incorrects")
            return objet
        except (ValueError, AttributeError, TypeError):
            return {"reponse":"Information insuffisante.","sources":[],"suffisant":False}

    def repondre_sans_rag(self, question):
        """Produit une réponse de référence sans procédures, pour comparer le RAG."""
        import time
        time.sleep(7.5)
        consigne = ("Réponds à la question à partir de tes connaissances générales. "
                    "Si tu ne sais pas, réponds Information insuffisante. "
                    "Réponds en JSON avec reponse, sources (liste vide), suffisant (booléen).")
        rep = self._chat_json([{"role":"system","content":consigne},
                               {"role":"user","content":question}])
        try:
            objet = json.loads(rep.choices[0].message.content)
            return {"reponse":str(objet.get("reponse", "")), "sources":[],
                    "suffisant":bool(objet.get("suffisant", False))}
        except (ValueError, AttributeError, TypeError):
            return {"reponse":"", "sources":[], "suffisant":False}

    def completer_avec_outils(self, messages, schemas, modele=None):
        """Demande une décision d'outil à Groq et applique la pause token du cours."""
        from groq import RateLimitError, BadRequestError
        from types import SimpleNamespace
        for tentative in range(2):
            try:
                reponse = self.client.chat.completions.create(
                    model=modele or config.MODELE_TEXTE, temperature=0.0,
                    messages=messages, tools=schemas, tool_choice="auto")
                total = getattr(getattr(reponse, "usage", None), "total_tokens", 0) or 0
                time.sleep(total / 8000 * 60)
                return reponse
            except RateLimitError:
                if tentative:
                    raise
                time.sleep(7.5)
            except BadRequestError as erreur:
                # Le modèle a produit des arguments invalides; on renvoie un message
                # sans appel d'outil pour que la boucle puisse se terminer proprement.
                msg = SimpleNamespace(
                    content=f"Appel d'outil refusé par l'API : {erreur}",
                    tool_calls=None)
                return SimpleNamespace(choices=[SimpleNamespace(message=msg)])

def obtenir_fournisseur():
    """Construit le fournisseur explicitement demandé par la configuration."""
    if config.MODE == "reel": return FournisseurGroq()
    return FournisseurSimule()
