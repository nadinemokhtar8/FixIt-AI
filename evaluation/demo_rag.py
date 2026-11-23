"""Montre trois cas RAG reproductibles sans appel à un LLM distant."""
from app.rag import repondre

def main():
    """Affiche une réponse sourcée, un refus et une erreur connue de recherche."""
    demonstrations = [
        ("RÉUSSITE — source attendue P14", "Quelle est la durée de garantie ?"),
        ("REFUS ATTENDU — question hors procédures", "Pouvez-vous réparer ma voiture ?"),
        ("ERREUR CONNUE — faux positif Q38", "Quelle est la politique de télétravail ?"),
    ]
    print("Démo RAG locale — MiniLM + recherche de passages; aucune réponse Groq mesurée")
    for titre, question in demonstrations:
        resultat = repondre(question, mode="simule")
        print(f"\n{titre}\nQuestion : {question}")
        print(f"Score top1 : {resultat['score_top1']:.3f} | Seuil : {resultat['seuil']:.2f}")
        print(f"Réponse : {resultat['reponse']}")
        print(f"Sources : {resultat['sources']} | Suffisant : {resultat['suffisant']}")

if __name__ == "__main__":
    main()
