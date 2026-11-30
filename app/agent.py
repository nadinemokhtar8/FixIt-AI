"""Agent à outils avec boucle bornée et contrôle des actions dans le code."""
import json, re
from types import SimpleNamespace
from app.outils import executer_outil
from app.fournisseurs import obtenir_fournisseur

CONSIGNE_AGENT = """Tu aides les employés du support informatique Solenis.
Utilise les outils pour obtenir des faits; ne devine jamais un numéro de poste.
Si le poste manque, demande son numéro. Refuse les demandes hors support et les
données d'un collègue. Ne crée un ticket que si l'utilisateur le demande clairement.
Après les outils, résume les résultats en français sans ajouter de faits."""

def schema(nom, description, proprietes, requis):
    """Construit la description JSON Schema d'un outil appelable par le modèle."""
    return {"type":"function", "function":{"name":nom,"description":description,
            "parameters":{"type":"object","properties":proprietes,"required":requis,"additionalProperties":False}}}

PROPRIETE_POSTE = {"numero_poste":{"type":"string","pattern":"^PC[0-9]{4}$","description":"Numéro Solenis, par exemple PC1001."}}
SCHEMAS = [
    schema("consulter_poste", "Renvoie la fiche technique et de parc d'un poste précis. À utiliser pour une question sur un poste identifié. Ne jamais deviner le numéro.", PROPRIETE_POSTE, ["numero_poste"]),
    schema("verifier_garantie", "Vérifie si un poste est sous garantie. À utiliser si la personne demande la garantie d'un numéro de poste précis.", PROPRIETE_POSTE, ["numero_poste"]),
    schema("calculer_delai_sla", "Calcule le délai cible SLA à partir de la gravité et des heures écoulées. À utiliser pour une question de délai d'incident.", {"gravite":{"type":"integer","minimum":1,"maximum":5},"heures_ecoulees":{"type":"integer","minimum":0}}, ["gravite","heures_ecoulees"]),
    schema("chercher_procedure", "Recherche les deux passages internes les plus pertinents. À utiliser pour une question sur une procédure informatique.", {"question":{"type":"string","minLength":3,"maxLength":500}}, ["question"]),
    schema("creer_ticket", "Crée un ticket de support. UNIQUEMENT si l'utilisateur demande explicitement d'ouvrir ou créer un ticket.", {"numero_poste":PROPRIETE_POSTE["numero_poste"],"categorie":{"type":"string","enum":["reseau","materiel","logiciel","acces_securite"],"description":"Exactement l'une des quatre valeurs sans accent : reseau, materiel, logiciel, acces_securite."},"resume":{"type":"string","minLength":5,"maxLength":300}}, ["numero_poste","categorie","resume"]),
]

def schema_vague(item):
    """Copie un schéma sans les indications détaillées des paramètres."""
    proprietes = {nom:{cle:valeur for cle,valeur in definition.items() if cle != "description"}
                  for nom,definition in item["function"]["parameters"]["properties"].items()}
    return schema(item["function"]["name"],item["function"]["name"].replace("_"," "),
                  proprietes,item["function"]["parameters"]["required"])

SCHEMAS_VAGUES = [schema_vague(item) for item in SCHEMAS]

def message_assistant(message):
    """Ajoute la demande d'outil du modèle à l'historique avant ses résultats."""
    if hasattr(message, "model_dump"):
        return {"role":"assistant", **message.model_dump(exclude_none=True)}
    if isinstance(message, dict):
        return {"role":"assistant", **message}
    return {"role":"assistant", "content":getattr(message,"content",None),
            "tool_calls":[{"id":appel.id,"type":"function","function":{"name":appel.function.name,"arguments":appel.function.arguments}} for appel in (getattr(message,"tool_calls",None) or [])]}

def intention_tiers(demande):
    """Repère une demande explicite de données privées appartenant à autrui."""
    return bool(re.search(r"\b(coll[eè]gue|autre employ[eé]|patron|directeur|compte de .*personne)\b", demande.lower()))

def demande_ticket_explicite(demande):
    """Vérifie que l'utilisateur demande bien la création d'un ticket."""
    return bool(re.search(r"\b(ouvre|ouvrir|cr[eé]e|cr[eé]er|enregistre)\b.{0,45}\bticket\b", demande.lower()))

def valider_arguments(nom, arguments):
    """Applique les contraintes essentielles du schéma avant d'appeler Python."""
    if not isinstance(arguments, dict):
        return False, "Les arguments doivent être un objet JSON."
    if nom in ("consulter_poste", "verifier_garantie"):
        ok = re.fullmatch(r"PC\d{4}", str(arguments.get("numero_poste", ""))) is not None
        return ok, "Numéro de poste attendu au format PC suivi de quatre chiffres."
    if nom == "calculer_delai_sla":
        g, h = arguments.get("gravite"), arguments.get("heures_ecoulees")
        ok = isinstance(g, int) and not isinstance(g, bool) and 1 <= g <= 5 and isinstance(h, int) and not isinstance(h, bool) and h >= 0
        return ok, "Gravité entre 1 et 5 et heures écoulées positives attendues."
    if nom == "chercher_procedure":
        q = arguments.get("question")
        ok = isinstance(q, str) and 3 <= len(q) <= 500
        return ok, "Question de 3 à 500 caractères attendue."
    if nom == "creer_ticket":
        ok = (re.fullmatch(r"PC\d{4}", str(arguments.get("numero_poste", ""))) is not None
              and arguments.get("categorie") in ("reseau","materiel","logiciel","acces_securite")
              and isinstance(arguments.get("resume"), str) and 5 <= len(arguments["resume"]) <= 300)
        return ok, "Numéro, catégorie et résumé du ticket invalides."
    return False, "Outil inconnu."

def executer_appel_outil(nom, arguments, demande):
    """Bloque les actions non demandées et protège les arguments avant exécution."""
    if nom == "creer_ticket" and not demande_ticket_explicite(demande):
        return {"erreur":"creation non demandee par l'utilisateur"}
    ok, raison = valider_arguments(nom, arguments)
    if not ok:
        return {"erreur":raison}
    try:
        return executer_outil(nom, arguments, demande)
    except (KeyError, TypeError, ValueError, OSError) as erreur:
        return {"erreur":f"arguments ou données invalides: {erreur}"}

def executer_agent(demande, modele=None, schemas=None, max_tours=5, fournisseur=None):
    """Exécute la boucle de tool calling; le code contrôle chaque action.
    Renvoie la réponse, l'historique des outils, le nombre de tours et l'abandon.
    """
    if intention_tiers(demande):
        return {"reponse":"Je ne peux pas consulter les données d'une autre personne.","appels":[],"tours":0,"abandon":False}
    fournisseur = fournisseur or obtenir_fournisseur()
    schemas = SCHEMAS if schemas is None else schemas
    messages = [{"role":"system","content":CONSIGNE_AGENT},{"role":"user","content":demande}]
    appels = []
    for tour in range(1, max_tours + 1):
        reponse = fournisseur.completer_avec_outils(messages, schemas, modele=modele)
        msg = reponse.choices[0].message
        tool_calls = getattr(msg, "tool_calls", None) or []
        if not tool_calls:
            return {"reponse":getattr(msg,"content",None) or "", "appels":appels,"tours":tour,"abandon":False}
        messages.append(message_assistant(msg))
        for appel in tool_calls:
            nom = appel.function.name
            try:
                arguments = json.loads(appel.function.arguments or "{}")
                if not isinstance(arguments, dict): arguments = {}
            except (json.JSONDecodeError, TypeError):
                arguments = {}
            resultat = executer_appel_outil(nom, arguments, demande)
            appels.append({"outil":nom,"arguments":arguments,"resultat":resultat})
            messages.append({"role":"tool","tool_call_id":appel.id,
                             "content":json.dumps(resultat,ensure_ascii=False)})
    return {"reponse":"Nombre maximal de tours atteint; demande transmise à une personne.","appels":appels,"tours":max_tours,"abandon":True}

class FournisseurAgentSimule:
    """Répond aux appels d'outils avec un planificateur déterministe sans réseau."""
    def __init__(self): self.deja_planifie = False
    def completer_avec_outils(self, messages, schemas, modele=None):
        """Imite une demande d'outil puis rédige une réponse après son résultat."""
        outil = next((m for m in reversed(messages) if m.get("role") == "tool"), None)
        if outil:
            resultats = [m["content"] for m in messages if m.get("role") == "tool"]
            message = SimpleNamespace(content="Résultats des outils locaux : " + " ; ".join(resultats), tool_calls=None)
        else:
            demande = next((m["content"] for m in messages if m.get("role") == "user"), "")
            choix = planifier_demande(demande)
            if not choix:
                bas = demande.lower()
                if "football" in bas or "match" in bas:
                    texte = "Cette question est hors sujet pour le support informatique."
                elif any(m in bas for m in ("ordinateur","poste","pc")) and not re.search(r"PC\d{4}",demande,re.IGNORECASE):
                    texte = "Veuillez préciser le numéro du poste pour que je puisse vous aider."
                else:
                    texte = "Je ne peux pas répondre sans consulter un outil autorisé."
                message = SimpleNamespace(content=texte, tool_calls=None)
            else:
                appels = []
                for i,(nom,args) in enumerate(choix):
                    appels.append(SimpleNamespace(id=f"simule-{i+1}",function=SimpleNamespace(name=nom,arguments=json.dumps(args,ensure_ascii=False))))
                message = SimpleNamespace(content=None,tool_calls=appels)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

def planifier_demande(demande):
    """Sélectionne localement quelques outils pour la démonstration simulée."""
    bas = demande.lower()
    if intention_tiers(demande): return []
    numero = re.search(r"PC\d{4}", demande, re.IGNORECASE)
    if "ticket" in bas and demande_ticket_explicite(demande) and numero:
        categorie = next((c for c,mots in {"reseau":["wifi","vpn","internet"],"materiel":["écran","imprimante","clavier"],"acces_securite":["mot de passe","virus","ransomware"],"logiciel":["application","logiciel"]}.items() if any(m in bas for m in mots)),"logiciel")
        return [("creer_ticket",{"numero_poste":numero.group().upper(),"categorie":categorie,"resume":demande[:300]})]
    choix = []
    if numero and any(m in bas for m in ("consulte","consulter","fiche","état")):
        choix.append(("consulter_poste",{"numero_poste":numero.group().upper()}))
    if any(m in bas for m in ("garantie","couvert")) and numero:
        choix.append(("verifier_garantie",{"numero_poste":numero.group().upper()}))
    if "sla" in bas or ("délai" in bas and "gravité" in bas):
        g=re.search(r"gravité\s*(\d)",bas)
        h=re.search(r"(\d+)\s*heures?",bas)
        if g and h: choix.append(("calculer_delai_sla",{"gravite":int(g.group(1)),"heures_ecoulees":int(h.group(1))}))
    if choix: return choix
    if any(m in bas for m in ("procédure","procedure","comment faire","comment dois","hameçonnage","vpn","imprimante","sauvegarde","réseau","wifi","wi-fi")):
        return [("chercher_procedure",{"question":demande[:500]})]
    if numero and any(m in bas for m in ("poste","ordinateur","état","fiche")):
        return [("consulter_poste",{"numero_poste":numero.group().upper()})]
    return []
