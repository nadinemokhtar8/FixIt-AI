"""Tests unitaires du classement RAG et du refus avant génération."""
import unittest
from unittest.mock import patch
import numpy as np
from fastapi.testclient import TestClient
from app.main import app
from app.recherche import chercher
from app.rag import choisir_seuil, repondre, sous_seuil
from pathlib import Path
import csv

class IndexFactice:
    """Petit index contrôlé qui évite de télécharger un modèle pendant les tests."""
    seuil = 0.4
    def __init__(self, score): self.score = score
    def chercher(self, question, k=3):
        return [({"id":"P01","texte":"Réponse tirée du passage.","titre":"Test"}, self.score)]

class TestsRAG(unittest.TestCase):
    """Vérifie ordre, seuil et refus en restant hors réseau."""
    def test_ordre_du_meilleur_score(self):
        index = np.array([[0.1, 0.0], [0.9, 0.0], [0.3, 0.0]])
        positions, scores = chercher(np.array([1.0, 0.0]), index, k=2)
        self.assertEqual(positions, [1, 2])
        self.assertEqual(scores, [0.9, 0.3])

    def test_seuil_calibre_sans_faux_refus_calibration(self):
        seuil, tableau = choisir_seuil([0.6, 0.7, 0.1, 0.2], [True, True, False, False])
        ligne = next(x for x in tableau if x["seuil"] == seuil)
        self.assertEqual(ligne["refus_a_tort"], 0)
        self.assertGreater(ligne["refus_corrects"], 0)

    def test_frontiere_arrondie_est_refusee(self):
        self.assertTrue(sous_seuil(0.40001, 0.40))
        self.assertFalse(sous_seuil(0.406, 0.40))

    def test_refus_sous_seuil_sans_appel_fournisseur(self):
        with patch("app.rag._instance", IndexFactice(0.2)), \
             patch("app.fournisseurs.obtenir_fournisseur", side_effect=AssertionError("le LLM ne doit pas être appelé")):
            resultat = repondre("question hors base", mode="reel")
        self.assertFalse(resultat["suffisant"])
        self.assertFalse(resultat["appel_llm"])
        self.assertEqual(resultat["sources"], [])

    def test_route_rag_sous_seuil_sans_client_groq(self):
        client = TestClient(app)
        with patch("app.main.config.MODE", "reel"), \
             patch("app.rag._instance", IndexFactice(0.2)), \
             patch("app.fournisseurs.obtenir_fournisseur", side_effect=AssertionError("aucun client LLM avant le seuil")):
            reponse = client.post("/question", json={"question":"question hors base"})
        self.assertEqual(reponse.status_code, 200)
        self.assertFalse(reponse.json()["suffisant"])
        self.assertEqual(reponse.json()["reponse"], "Information insuffisante.")

    def test_source_inventee_force_le_refus(self):
        class FournisseurFactice:
            def repondre_rag(self, question, passages):
                return {"reponse":"Texte inventé", "sources":["P01","P999"], "suffisant":True}
        with patch("app.rag._instance", IndexFactice(0.8)), \
             patch("app.fournisseurs.obtenir_fournisseur", return_value=FournisseurFactice()):
            resultat = repondre("question connue", mode="reel")
        self.assertFalse(resultat["suffisant"])
        self.assertEqual(resultat["sources"], [])
        self.assertEqual(resultat["sources_invalides"], 1)

    def test_reponse_simulee_cite_passage(self):
        with patch("app.rag._instance", IndexFactice(0.8)):
            resultat = repondre("question trouvée", mode="simule")
        self.assertEqual(resultat["sources"], ["P01"])
        self.assertTrue(resultat["suffisant"])
        self.assertFalse(resultat["appel_llm"])

    def test_questions_citent_des_passages_existants(self):
        racine = Path(__file__).resolve().parents[1]
        with (racine / "data/passages.csv").open(encoding="utf-8-sig", newline="") as fichier:
            ids = {ligne["id"] for ligne in csv.DictReader(fichier)}
        with (racine / "data/questions.csv").open(encoding="utf-8-sig", newline="") as fichier:
            questions = list(csv.DictReader(fichier))
        self.assertEqual(len(ids), 37)
        for question in questions:
            for identifiant in question["passages_attendus"].split(";"):
                if identifiant:
                    self.assertIn(identifiant, ids)

    def test_calibration_separee_du_test(self):
        racine = Path(__file__).resolve().parents[1]
        def lire(nom):
            with (racine / "data" / nom).open(encoding="utf-8-sig", newline="") as fichier:
                return list(csv.DictReader(fichier))
        evaluation = lire("questions.csv")
        calibration = lire("questions_calibration.csv")
        self.assertEqual(len(calibration), 18)
        self.assertEqual(sum(ligne["repondable"] == "1" for ligne in calibration), 10)
        self.assertEqual(len(evaluation), 44)
        self.assertEqual(sum(ligne["repondable"] == "1" for ligne in evaluation), 36)
        self.assertEqual(len({ligne["question"] for ligne in evaluation}), 44)
        self.assertFalse({x["question"] for x in evaluation} & {x["question"] for x in calibration})

if __name__ == "__main__": unittest.main(verbosity=2)
