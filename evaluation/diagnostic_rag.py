"""Diagnostique séparément recherche et rédaction RAG depuis les JSON locaux."""
import json
from pathlib import Path

from evaluation.diagnostic import diagnostic


RACINE = Path(__file__).resolve().parents[1]
RESULTATS = RACINE / "resultats"


def calculer():
    """Construit le 2×2 des 36 questions avec faits rescored et passages top 3."""
    reponses = json.loads(
        (RESULTATS / "reponses_rag_reelles_rescore.json").read_text(encoding="utf-8")
    )
    questions = json.loads(
        (RESULTATS / "reponses_rag_reelles_rescore.json").read_text(encoding="utf-8")
    )
    lignes_questions = {}
    import csv
    with (RACINE / "data/questions.csv").open(encoding="utf-8-sig", newline="") as fichier:
        lignes_questions = {ligne["id"]: ligne for ligne in csv.DictReader(fichier)}

    traces = reponses["sorties"]["avec_rag"]["traces"]
    justes = []
    trouves = []
    ids = []
    for trace in traces:
        question = lignes_questions[trace["id"]]
        if question["repondable"] != "1":
            continue
        attendus = {identifiant for identifiant in question["passages_attendus"].split(";") if identifiant}
        top3 = {passage["id"] for passage in trace.get("passages", [])[:3]}
        ids.append(trace["id"])
        trouves.append(bool(attendus & top3))
        justes.append(trace["faits_ok_rescore"])

    cases = diagnostic(trouves, justes)
    assert len(ids) == 36, f"36 questions répondables attendues, reçu {len(ids)}"
    assert sum(cases.values()) == 36, f"Les 4 cases doivent totaliser 36, reçu {sum(cases.values())}"
    return {
        "mode": "mesure réelle rescored; diagnostic local sans API",
        "modele": reponses["modele"],
        "n": len(ids),
        "methode": "passage attendu présent dans les 3 premiers et faits de réponse rescored",
        "cases": cases,
        "denominateur_verifie": sum(cases.values()),
        "ids_repondables": ids,
    }


def texte_tableau(resultat):
    """Renvoie un tableau lisible et une interprétation fondée sur les effectifs."""
    cases = resultat["cases"]
    lignes = [
        "Diagnostic RAG 2×2 — MESURES LOCALES sur traces Groq sauvegardées",
        "Pas d'appel réseau; dénominateur: 36 questions répondables.",
        "",
        "| Recherche top 3 | Faits réponse corrects | Cas |",
        "|---|---|---:|",
        f"| Passage attendu trouvé | Oui (ok) | {cases['ok']} |",
        f"| Passage attendu trouvé | Non (generation_ratee) | {cases['generation_ratee']} |",
        f"| Passage attendu manqué | Oui (juste_sans_le_bon_passage) | {cases['juste_sans_le_bon_passage']} |",
        f"| Passage attendu manqué | Non (recherche_ratee) | {cases['recherche_ratee']} |",
        f"| **Total** |  | **{resultat['denominateur_verifie']}** |",
        "",
    ]
    if cases["generation_ratee"] >= cases["recherche_ratee"]:
        lignes.append(
            "Priorité : améliorer la rédaction/grounding. Parmi les cas où la recherche trouve une source attendue, "
            f"{cases['generation_ratee']} réponses restent incomplètes ou fausses; la recherche seule a raté {cases['recherche_ratee']} cas avec réponse fausse."
        )
    else:
        lignes.append(
            "Priorité : améliorer la recherche. Les réponses fausses après une recherche manquée "
            f"({cases['recherche_ratee']}) dépassent les échecs de rédaction malgré une source trouvée ({cases['generation_ratee']})."
        )
    return "\n".join(lignes) + "\n"


def main():
    """Écrit le diagnostic JSON et son tableau texte sans toucher aux résultats réels."""
    resultat = calculer()
    chemin_json = RESULTATS / "diagnostic_rag.json"
    chemin_json.write_text(json.dumps(resultat, ensure_ascii=False, indent=2), encoding="utf-8")
    tableau = texte_tableau(resultat)
    (RESULTATS / "diagnostic_rag.txt").write_text(tableau, encoding="utf-8")
    print(tableau, end="")


if __name__ == "__main__":
    main()
