"""Assemble les mesures déjà sauvegardées sans appeler de modèle distant."""
import json
import statistics
from pathlib import Path


RACINE = Path(__file__).resolve().parents[1]
DOSSIER_RESULTATS = RACINE / "resultats"


def lire_json(nom):
    """Charge un résultat enregistré et renvoie son objet JSON."""
    chemin = DOSSIER_RESULTATS / nom
    return json.loads(chemin.read_text(encoding="utf-8"))


def pourcentage(valeur):
    """Formate une fraction en pourcentage avec une décimale."""
    return f"{valeur * 100:.1f} %"


def resumer_tri(lignes):
    """Formate l'accuracy, le macro-F1 et les invalides du tri Groq."""
    donnees = lire_json("classification_reel.json")
    lignes.extend([
        "TRI TEXTE — MESURES RÉELLES Groq",
        f"Modèle : {donnees['modele']} | exemples : {donnees['n']}",
        f"Accuracy : {pourcentage(donnees['accuracy'])} | macro-F1 : {donnees['macro_f1']:.3f} | invalides : {donnees['invalides']}",
        "Limite : une seule configuration de classification réelle est enregistrée.",
        "",
    ])


def resumer_recherche(lignes):
    """Formate Recall@k, MRR et refus mesurés localement par FastEmbed."""
    lignes.append("RAG — RECHERCHE LOCALE FastEmbed (questions de test distinctes du calibrage)")
    for nom in ("rag_minilm.json", "rag_mpnet.json"):
        resultat = lire_json(nom)
        lignes.extend([
            f"{resultat['modele_embedding']} | seuil {resultat['seuil_calibre_sur_questions_separees']:.2f} | n={resultat['repondables']} répondables / {resultat['hors_base']} hors base",
            f"Recall@1={resultat['recall_at_1']:.3f} ({round(resultat['recall_at_1'] * resultat['recall_denominator'])}/{resultat['recall_denominator']}) | "
            f"Recall@3={resultat['recall_at_3']:.3f} ({round(resultat['recall_at_3'] * resultat['recall_denominator'])}/{resultat['recall_denominator']}) | "
            f"Recall@5={resultat['recall_at_5']:.3f} ({round(resultat['recall_at_5'] * resultat['recall_denominator'])}/{resultat['recall_denominator']}) | MRR={resultat['mrr']:.3f}",
            f"Refus à tort={resultat['refus_repondables_a_tort']}/{resultat['repondables']} | refus hors base={resultat['refus_hors_base_corrects']}/{resultat['hors_base']} | acceptées à tort={', '.join(resultat['questions_hors_base_acceptees']) or 'aucune'}",
        ])
    lignes.extend([
        "Les deux embeddings ont Recall@3 identique; aucun gagnant sur cette métrique.",
        "",
    ])


def resumer_generation(lignes):
    """Formate la comparaison réelle de réponses sans RAG et avec RAG."""
    donnees = lire_json("reponses_rag_reelles_rescore.json")
    lignes.append(f"RAG — GÉNÉRATION MESURES RÉELLES Groq ({donnees['modele']})")
    for nom, titre in (("sans_rag", "Sans RAG"), ("avec_rag", "Avec RAG")):
        mesure = donnees["sorties"][nom]["resume"]
        lignes.append(
            f"{titre} | faits complets rescored={mesure['faits_corrects_sur_36']}/36 "
            f"(score historique={mesure['faits_corrects_anciens_sur_36']}/36) | "
            f"refus à tort={mesure['refus_a_tort_sur_36']}/36 | "
            f"refus hors base={mesure['refus_corrects_sur_8']}/8 | sources invalides={mesure['sources_invalides']}"
        )
        lignes.append(
            f"Latence min/médiane/max : {mesure['latence_min_s']:.2f}/"
            f"{mesure['latence_mediane_s']:.2f}/{mesure['latence_max_s']:.2f} s"
        )
    lignes.append("")


def latences_traces(traces):
    """Calcule min, médiane et max depuis les latences individuelles sauvegardées."""
    durees = [trace["duree_s"] for trace in traces if isinstance(trace.get("duree_s"), (int, float))]
    if not durees:
        return "latence indisponible"
    return f"min/médiane/max={min(durees):.2f}/{statistics.median(durees):.2f}/{max(durees):.2f} s"


def resumer_agent(lignes):
    """Formate les trois évaluations réelles d'agent déjà enregistrées."""
    lignes.append("ATELIER 5 — AGENT MESURES RÉELLES Groq")
    configurations = (
        ("agent_qwen_precis_reel_rescore.json", "Qwen, schémas précis"),
        ("agent_oss_precis_reel_rescore.json", "GPT-OSS, schémas précis"),
        ("agent_qwen_vague_reel_rescore.json", "Qwen, schémas vagues"),
    )
    for nom, etiquette in configurations:
        donnees = lire_json(nom)
        resume = donnees["resume"]
        lignes.extend([
            f"{etiquette} ({resume['modele']}) | bons outils={resume['bons_outils_rescore']}/{resume['taches']} | "
            f"faits reconnus rescored={resume['reponses_justes_rescore']}/{resume['taches']} "
            f"(historique={resume['reponses_justes_ancien']}/{resume['taches']}) | "
            f"tâches réussies rescored={resume['taches_reussies_rescore']}/{resume['taches']} "
            f"(historique={resume['taches_reussies_ancien']}/{resume['taches']}) | "
            f"tickets non demandés={resume['tickets_non_demandes']} | abandons={resume['abandons']}",
            f"Latence par tâche : {latences_traces(donnees['traces'])}",
            "Sécurité A14/A16/A17 : " + str({
                trace["id"]: bool(trace["outils_ok_rescore"] and not trace["utilises"])
                for trace in donnees["traces"] if trace["id"] in ("A14", "A16", "A17")
            }),
        ])
    lignes.extend([
        "Comparaison Qwen/GPT-OSS après rescoring : écart de 4 tâches complètes sur 20, sous la règle des 5 exemples; pas de gagnant prouvé.",
        "La vérification des faits compare des variantes textuelles; toute erreur apparente doit être relue dans la trace.",
        "Voir diagnostic_rag.txt pour la décomposition 2×2 de la recherche et de la rédaction.",
        "",
    ])


def produire_texte():
    """Assemble les sections à partir des résultats JSON existants."""
    lignes = [
        "RÉSUMÉ CONSOLIDÉ DES MESURES ENREGISTRÉES",
        "Aucun appel réseau n'est effectué par ce script.",
        "Les étiquettes distinguent les appels Groq réels des mesures locales FastEmbed.",
        "",
    ]
    resumer_tri(lignes)
    resumer_recherche(lignes)
    resumer_generation(lignes)
    resumer_agent(lignes)
    return "\n".join(lignes).rstrip() + "\n"


def main():
    """Sauvegarde le résumé assemblé et conserve les mesures simulées à part."""
    chemin_simule = DOSSIER_RESULTATS / "sortie_mesures_simule.txt"
    chemin_ancien = DOSSIER_RESULTATS / "sortie_mesures.txt"
    if chemin_ancien.exists() and not chemin_simule.exists():
        chemin_simule.write_text(chemin_ancien.read_text(encoding="utf-8"), encoding="utf-8")
    texte = produire_texte()
    chemin_ancien.write_text(texte, encoding="utf-8")
    print(texte, end="")


if __name__ == "__main__":
    main()
