"""Vérifie le tableau 2×2 RAG à partir des traces locales déjà sauvegardées."""
import unittest

from evaluation.diagnostic_rag import calculer


class TestsDiagnosticRAG(unittest.TestCase):
    """Vérifie que les quatre cases du diagnostic couvrent 36 questions."""
    def test_quatre_cases_totalisent_36(self):
        resultat = calculer()
        self.assertEqual(resultat["n"], 36)
        self.assertEqual(resultat["denominateur_verifie"], 36)
        self.assertEqual(sum(resultat["cases"].values()), 36)
        self.assertEqual(
            set(resultat["cases"]),
            {"ok", "generation_ratee", "juste_sans_le_bon_passage", "recherche_ratee"},
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
