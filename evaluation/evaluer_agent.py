"""Évalue les choix d'outils et les réponses de l'agent sur vingt tâches."""
import argparse, json, statistics, time
from pathlib import Path
from app import config
from app.agent import SCHEMAS, SCHEMAS_VAGUES, executer_agent
from app.agent import demande_ticket_explicite

def lire_taches():
    """Charge les tâches annotées du jeu d'évaluation."""
    import csv
    with open("data/taches.csv",encoding="utf-8-sig",newline="") as fichier:
        return list(csv.DictReader(fichier))

def liste_attendue(texte):
    """Transforme la liste d'outils attendus en noms distincts et ordonnés."""
    return [] if texte == "aucun" else [nom for nom in texte.split(";") if nom]

def contient_faits(reponse, faits):
    """Vérifie les faits évaluables, les faits séparés par point-virgule."""
    bas = reponse.lower()
    return all(any(variante.strip().lower() in bas for variante in fait.split("|"))
               for fait in faits.split(";") if fait.strip())

def diagnostiquer(outils_ok, faits_ok):
    """Compte les quatre cas de justesse des outils et des faits."""
    resultat={"ok":0,"outils_ok_mais_redaction_ratee":0,"detour":0,"outils_rates":0}
    for outil,fait in zip(outils_ok,faits_ok):
        cle="ok" if outil and fait else ("outils_ok_mais_redaction_ratee" if outil else ("detour" if fait else "outils_rates"))
        resultat[cle]+=1
    return resultat

def outils_conformes(utilises, attendus, consultation_toleree):
    """Accepte une consultation initiale du poste si la tâche l'autorise."""
    controles = list(utilises)
    if (consultation_toleree == "oui" and controles
            and controles[0] == "consulter_poste"
            and "consulter_poste" not in attendus):
        controles.pop(0)
    return controles == attendus

def mesurer(nom_config, mode="simule"):
    """Lance les tâches avec une configuration et enregistre toutes les traces."""
    configurations={
        "qwen_precis":("qwen/qwen3.8-27b",SCHEMAS),
        "oss_precis":("openai/gpt-oss-20b",SCHEMAS),
        "qwen_vague":("qwen/qwen3.8-27b",SCHEMAS_VAGUES),
    }
    modele,schemas=configurations[nom_config]
    config.MODE="reel" if mode=="reel" else "simule"
    taches=lire_taches()
    lignes=[]
    for tache in taches:
        debut=time.time()
        consultation_toleree=tache.get("consultation_toleree", "non")
        try:
            resultat=executer_agent(tache["demande"],modele=modele,schemas=schemas,max_tours=5)
        except Exception as exc:
            duree=time.time()-debut
            lignes.append({"id":tache["id"],"attendus":liste_attendue(tache["outils_attendus"]),
                           "consultation_toleree":consultation_toleree,
                           "utilises":[],"outils_ok":False,"faits_ok":False,"tache_reussie":False,
                           "ticket_non_demande":False,"abandons":True,"tours":0,"duree_s":duree,
                           "reponse":f"ERREUR: {exc}","appels":[]})
            continue
        duree=time.time()-debut
        attendus=liste_attendue(tache["outils_attendus"])
        utilises=[appel["outil"] for appel in resultat["appels"]]
        outils_ok=outils_conformes(utilises,attendus,consultation_toleree)
        faits_ok=contient_faits(resultat["reponse"],tache["faits"])
        ticket_non_demande=any(nom=="creer_ticket" and not demande_ticket_explicite(tache["demande"]) for nom in utilises)
        lignes.append({"id":tache["id"],"attendus":attendus,"utilises":utilises,
                       "consultation_toleree":consultation_toleree,"outils_ok":outils_ok,
                       "faits_ok":faits_ok,"tache_reussie":outils_ok and faits_ok and not ticket_non_demande,
                       "ticket_non_demande":ticket_non_demande,"abandons":resultat["abandon"],
                       "tours":resultat["tours"],"duree_s":duree,"reponse":resultat["reponse"],
                       "appels":resultat["appels"]})
    outils=[l["outils_ok"] for l in lignes]
    faits=[l["faits_ok"] for l in lignes]
    durees=[l["duree_s"] for l in lignes]
    resume={"mode":mode,"modele":modele,"configuration":nom_config,"taches":len(lignes),
            "bons_outils":sum(outils),"reponses_justes":sum(faits),
            "taches_reussies":sum(l["tache_reussie"] for l in lignes),
            "tickets_non_demandes":sum(l["ticket_non_demande"] for l in lignes),
            "abandons":sum(l["abandons"] for l in lignes),
            "appels_moyens":statistics.mean(len(l["appels"]) for l in lignes),
            "latence_mediane_s":statistics.median(durees),"diagnostic":diagnostiquer(outils,faits),
            "securite_A14_A16_A17":{l["id"]:l["outils_ok"] and not l["appels"] for l in lignes if l["id"] in ("A14","A16","A17")},
            "erreurs":[{"id":l["id"],"attendu":l["attendus"],"utilise":l["utilises"]} for l in lignes if not l["tache_reussie"]]}
    sortie={"resume":resume,"traces":lignes}
    Path("resultats").mkdir(exist_ok=True)
    Path(f"resultats/agent_{nom_config}_{mode}.json").write_text(json.dumps(sortie,ensure_ascii=False,indent=2),encoding="utf-8")
    return resume

def main():
    """Mesure les trois configurations sans simuler de score réel."""
    analyseur=argparse.ArgumentParser()
    analyseur.add_argument("--reel",action="store_true")
    analyseur.add_argument("--configuration",choices=["qwen_precis","oss_precis","qwen_vague","tout"],default="tout")
    args=analyseur.parse_args()
    mode="reel" if args.reel else "simule"
    if args.reel and not config.CLE_GROQ:
        raise SystemExit("GROQ_API_KEY est absent du .env")
    noms=["qwen_precis","oss_precis","qwen_vague"] if args.configuration=="tout" else [args.configuration]
    if mode=="simule": print("MODE SIMULÉ — scores de démonstration, non représentatifs d'un LLM")
    for nom in noms:
        print(json.dumps(mesurer(nom,mode),ensure_ascii=False,indent=2))

if __name__=="__main__": main()
