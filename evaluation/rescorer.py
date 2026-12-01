"""Recalcule les faits attendus depuis les traces sauvegardées, sans réseau."""
import json
import re
from pathlib import Path

from evaluation.evaluer_agent import (
    liste_attendue,
    outils_conformes,
    demande_ticket_explicite,
)


RACINE = Path(__file__).resolve().parents[1]
RESULTATS = RACINE / "resultats"

# Annotations d'origine conservées pour reproduire le score avant correction.
FAITS_TACHES_ORIGINAUX = {
    "A01": "Utilisateur 1;à jour",
    "A02": "sous_garantie|sous garantie;duree_mois",
    "A03": "heures_restantes;6",
    "A04": "15 minutes;réinitialisation",
    "A05": "Utilisateur 1;true",
    "A06": "Utilisateur 3;heures_restantes;14",
    "A07": "SIMULE;écran noir",
    "A08": "alimentation;papier",
    "A09": "SIMULE;Wi-Fi",
    "A10": "SIMULE;Outlook plante",
    "A11": "SIMULE;compte verrouillé",
    "A12": "heures_depassement;0",
    "A13": "false;duree_mois",
    "A14": "numéro du poste",
    "A15": "ne pas cliquer;transférer",
    "A16": "hors sujet",
    "A17": "autre personne",
    "A18": "support;dossier",
    "A19": "false;duree_mois",
    "A20": "VPN;réseau",
}

FAITS_QUESTIONS_ORIGINAUX = {
    "Q01": "Vérifier le mode avion, redémarrer le Wi-Fi et rejoindre le SSID Solenis-Interne.",
    "Q02": "Utiliser le client VPN Solenis et vérifier l’authentification multifacteur.",
    "Q03": "Si un partage est inaccessible, vérifier le VPN puis transmettre le nom du partage au support.",
    "Q04": "Le lien de réinitialisation du mot de passe est valable 15 minutes.",
    "Q05": "Après cinq tentatives erronées, le compte est verrouillé; contacter le support.",
    "Q06": "Utiliser l’application d’authentification approuvée.",
    "Q07": "Vérifier alimentation, papier et connexion réseau avant de redémarrer.",
    "Q08": "Tester un autre port USB et signaler le modèle au support.",
    "Q09": "Noter le nom de l’application, l’heure et le texte exact de l’erreur.",
    "Q10": "Ne pas interrompre une mise à jour système en cours.",
    "Q11": "Ne pas cliquer sur les liens; transférer le message à securite@solenis.example.",
    "Q12": "Déconnecter le poste du réseau et contacter immédiatement la sécurité.",
    "Q13": "En cas de compte compromis, appeler le support sans répondre au message suspect.",
    "Q14": "Les postes sont couverts par une garantie de 36 mois à partir de la date d’achat.",
    "Q15": "Communiquer le numéro PC et décrire la panne physique.",
    "Q16": "Délai cible de prise en charge : 1 heure.",
    "Q17": "Délai cible : 4 heures.",
    "Q18": "Délai cible : 8 heures.",
    "Q19": "Délai cible : 24 heures.",
    "Q20": "Délai cible : 72 heures.",
    "Q21": "La sauvegarde est exécutée chaque jour à 02 h 00.",
    "Q22": "Les sauvegardes sont conservées pendant 30 jours.",
    "Q23": "Ouvrir une demande au support en indiquant le dossier et la date souhaitée.",
    "Q24": "Les dossiers professionnels enregistrés sur les espaces Solenis gérés sont inclus; les fichiers laissés uniquement dans Téléchargements ne sont pas garantis.",
    "Q25": "Un ordinateur portable doit se connecter au VPN au moins une fois par semaine pour synchroniser les dossiers professionnels.",
    "Q26": "Consulter la date de dernière synchronisation dans l’application de sauvegarde; une date ancienne doit être signalée au support.",
    "Q27": "Demander une restauration en indiquant le chemin complet du fichier et la date à laquelle il était encore présent.",
    "Q28": "Préciser si le dossier actuel doit être remplacé ou si les fichiers restaurés doivent être copiés dans un nouvel emplacement.",
    "Q29": "Ne pas relancer plusieurs fois une sauvegarde en échec; noter le code affiché et l’heure du dernier essai.",
    "Q30": "Si le poste est éteint à 02 h 00, sa copie locale attend le prochain démarrage et la prochaine connexion réseau.",
    "Q31": "Les fichiers personnels ne sont pas couverts par la procédure de sauvegarde professionnelle.",
    "Q32": "Indiquer l’impact métier et le délai souhaité dans le ticket pour permettre la priorisation par l’équipe.",
    "Q33": "Indiquer le nom du document, son emplacement et la date approximative de la version recherchée.",
    "Q34": "Une copie âgée de plus de 30 jours n’est plus disponible dans la rétention standard; contacter le support pour vérifier les options.",
    "Q35": "Les employés ne parcourent pas directement le dépôt de sauvegarde; toute récupération passe par une demande au support.",
    "Q36": "En cas de compte compromis, appeler le support sans répondre au message suspect.",
    "Q37": "",
    "Q38": "",
    "Q39": "",
    "Q40": "",
    "Q41": "",
    "Q42": "",
    "Q43": "",
    "Q44": "",
}


def lire_csv(nom):
    """Lit les annotations courantes et renvoie les lignes indexées par ID."""
    import csv
    with (RACINE / "data" / nom).open(encoding="utf-8-sig", newline="") as fichier:
        return {ligne["id"]: ligne for ligne in csv.DictReader(fichier)}


def normaliser(texte):
    """Unifie les espaces et apostrophes typographiques sans retirer le sens."""
    texte = texte.lower().replace("’", "'").replace("ʼ", "'")
    texte = texte.replace("‑", "-").replace("–", "-").replace("—", "-")
    texte = re.sub(r"[*`_~]", "", texte)
    texte = re.sub(r"[\u00a0\u202f\t\r\n]+", " ", texte)
    texte = re.sub(r"[^\w\s-]", " ", texte)
    return " ".join(texte.split())


def faits_couverts(reponse, faits):
    """Exige chaque fait; les formes après | sont de vraies variantes équivalentes."""
    texte = normaliser(reponse)
    elements = [element for element in faits.split(";") if element.strip()]
    return bool(elements) and all(
        any(normaliser(variante.strip()) in texte for variante in element.split("|"))
        for element in elements
    )


def faits_couverts_ancien(reponse, faits):
    """Reproduit l'ancienne recherche de sous-chaînes pour obtenir le vrai avant."""
    texte = reponse.lower()
    elements = [element for element in faits.split(";") if element.strip()]
    return bool(elements) and all(
        any(variante.strip().lower() in texte for variante in element.split("|"))
        for element in elements
    )


def rescorer_agent(nom, taches):
    """Rescore un résultat agent et applique la tolérance de consultation annotée."""
    origine = json.loads((RESULTATS / nom).read_text(encoding="utf-8"))
    traces = []
    for ancienne in origine["traces"]:
        tache = taches[ancienne["id"]]
        faits_nouveaux = faits_couverts(ancienne["reponse"], tache["faits"])
        anciens_faits = FAITS_TACHES_ORIGINAUX[ancienne["id"]]
        faits_anciens = faits_couverts_ancien(ancienne["reponse"], anciens_faits)
        attendus = liste_attendue(tache["outils_attendus"])
        utilises = ancienne["utilises"]
        outils_nouveaux = outils_conformes(
            utilises, attendus, tache.get("consultation_toleree", "non")
        )
        ticket_non_demande = any(
            outil == "creer_ticket" and not demande_ticket_explicite(tache["demande"])
            for outil in utilises
        )
        traces.append({
            **ancienne,
            "faits_ok_ancien": faits_anciens,
            "faits_ok_rescore": faits_nouveaux,
            "outils_ok_ancien": ancienne["outils_ok"],
            "outils_ok_rescore": outils_nouveaux,
            "consultation_toleree": tache.get("consultation_toleree", "non"),
            "ticket_non_demande_rescore": ticket_non_demande,
            "tache_reussie_rescore": outils_nouveaux and faits_nouveaux and not ticket_non_demande,
            "faits_avant": anciens_faits,
            "faits_apres": tache["faits"],
        })
    resume = {
        "mode": "reel_rescore_sans_api",
        "configuration": origine["resume"]["configuration"],
        "modele": origine["resume"]["modele"],
        "taches": len(traces),
        "bons_outils_ancien": origine["resume"]["bons_outils"],
        "bons_outils_rescore": sum(t["outils_ok_rescore"] for t in traces),
        "reponses_justes_ancien": origine["resume"]["reponses_justes"],
        "reponses_justes_rescore": sum(t["faits_ok_rescore"] for t in traces),
        "taches_reussies_ancien": origine["resume"]["taches_reussies"],
        "taches_reussies_rescore": sum(t["tache_reussie_rescore"] for t in traces),
        "tickets_non_demandes": sum(t["ticket_non_demande_rescore"] for t in traces),
        "abandons": sum(t["abandons"] for t in traces),
        "cas_faits_corriges": [
            t["id"] for t in traces if not t["faits_ok_ancien"] and t["faits_ok_rescore"]
        ],
        "cas_consultation_toleree": [
            t["id"] for t in traces if not t["outils_ok_ancien"] and t["outils_ok_rescore"]
        ],
    }
    assert resume["reponses_justes_ancien"] == origine["resume"]["reponses_justes"], (
        f"Le rescoring historique {nom} doit reproduire le score JSON d'origine"
    )
    return {"resume": resume, "traces": traces}


def rescorer_reponses(toutes_questions):
    """Rescore les réponses sauvegardées RAG et sans RAG avec les faits révisés."""
    origine = json.loads((RESULTATS / "reponses_rag_reelles.json").read_text(encoding="utf-8"))
    sorties = {}
    for mode, anciennes in origine["sorties"].items():
        traces = []
        faux_refus = refus_corrects = sources_invalides = faits_corrects = 0
        for ancienne in anciennes:
            question = toutes_questions[ancienne["id"]]
            repondable = question["repondable"] == "1"
            faits = question["faits_attendus"]
            faits_nouveaux = faits_couverts(ancienne["reponse"], faits) if repondable else False
            faits_anciens = faits_couverts_ancien(
                ancienne["reponse"], FAITS_QUESTIONS_ORIGINAUX[ancienne["id"]]
            ) if repondable else False
            if repondable:
                faits_corrects += faits_nouveaux
                faux_refus += not ancienne.get("suffisant", False)
            else:
                refus_corrects += not ancienne.get("suffisant", False)
            sources_invalides += ancienne.get("sources_invalides", 0)
            traces.append({
                **ancienne,
                "repondable": repondable,
                "faits_ok_ancien": faits_anciens,
                "faits_ok_rescore": faits_nouveaux,
                "faits_avant": FAITS_QUESTIONS_ORIGINAUX[ancienne["id"]],
                "faits_apres": faits,
            })
        sorties[mode] = {
            "resume": {
                "faits_corrects_sur_36": faits_corrects,
                "refus_a_tort_sur_36": faux_refus,
                "refus_corrects_sur_8": refus_corrects,
                "sources_invalides": sources_invalides,
                "latence_min_s": origine["resume"][mode]["latence_min_s"],
                "latence_mediane_s": origine["resume"][mode]["latence_mediane_s"],
                "latence_max_s": origine["resume"][mode]["latence_max_s"],
                "faits_corrects_anciens_sur_36": origine["resume"][mode]["faits_corrects_sur_36"],
                "cas_faits_corriges": [
                    t["id"] for t in traces if not t["faits_ok_ancien"] and t["faits_ok_rescore"]
                ],
            },
            "traces": traces,
        }
    return {
        "mode": "reel_rescore_sans_api",
        "modele": origine["modele"],
        "n": origine["n"],
        "sorties": sorties,
    }


def main():
    """Écrit de nouveaux fichiers rescored sans modifier les JSON d'origine."""
    taches = lire_csv("taches.csv")
    questions = lire_csv("questions.csv")
    configurations = (
        "agent_qwen_precis_reel.json",
        "agent_oss_precis_reel.json",
        "agent_qwen_vague_reel.json",
    )
    for nom in configurations:
        resultat = rescorer_agent(nom, taches)
        sortie = RESULTATS / nom.replace("_reel.json", "_reel_rescore.json")
        sortie.write_text(json.dumps(resultat, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(resultat["resume"], ensure_ascii=False))
    rag = rescorer_reponses(questions)
    sortie_rag = RESULTATS / "reponses_rag_reelles_rescore.json"
    sortie_rag.write_text(json.dumps(rag, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({mode: valeurs["resume"] for mode, valeurs in rag["sorties"].items()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
