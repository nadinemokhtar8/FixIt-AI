"""Vérifie métriques, règles, validation des fichiers et jeux de données."""
import csv, json, unittest
from pathlib import Path
from evaluation.metriques import accuracy, scores_par_classe, f1_macro, recall_at_k, mrr
from app.regles_metier import appliquer_regles
from app.validation_fichiers import valider

class TestsBase(unittest.TestCase):
    def test_metriques_parfaites(self):
        vrais = ["a", "b"]
        self.assertEqual(accuracy(vrais, vrais), 1)
        self.assertEqual(f1_macro(scores_par_classe(vrais, vrais, ["a", "b"])), 1)
    def test_recall_mrr(self):
        self.assertEqual(recall_at_k([["P1"]], [["P1", "P2"]], 1), 1)
        self.assertEqual(mrr([["P2"]], [["P1", "P2"]]), 0.5)
    def test_regle_critique(self):
        self.assertEqual(appliquer_regles("ransomware", "acces_securite")[2], "R-CRITIQUE")
    def test_fichier(self):
        self.assertEqual(valider(b"\x89PNG\r\n\x1a\nrest", "image/", 100), 200)
        self.assertEqual(valider(b"", "image/", 100), 422)
        self.assertEqual(valider(b"MZfake", "image/", 100), 415)
    def test_donnees(self):
        with open("data/tickets.csv", encoding="utf-8") as f: lignes = list(csv.DictReader(f))
        self.assertEqual(len(lignes), 72)
        comptes = {c: sum(x["categorie"] == c for x in lignes) for c in ("reseau", "logiciel", "materiel", "acces_securite")}
        self.assertEqual(comptes, {"reseau": 22, "logiciel": 20, "materiel": 16, "acces_securite": 14})

if __name__ == "__main__": unittest.main()
