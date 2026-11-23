"""Tests positifs et tests d'échec attendu pour la démonstration orale."""
import sys
from pathlib import Path
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

class TestsDemonstrationProfesseur(unittest.TestCase):
    """Vérifie un cas qui réussit et plusieurs cas rejetés proprement."""
    def test_reussite_ticket_reseau(self):
        """Un ticket réseau simple doit donner une catégorie exploitable."""
        reponse = client.post("/incident", json={"texte": "Le Wi-Fi est lent dans le bureau"})
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(reponse.json()["categorie"], "reseau")

    def test_revue_ticket_critique(self):
        """Un incident ransomware doit être envoyé en revue, sans plantage."""
        reponse = client.post("/incident", json={"texte": "ransomware chiffre les fichiers du service"})
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(reponse.json()["statut"], "revue_humaine")
        self.assertEqual(reponse.json()["regle_appliquee"], "R-CRITIQUE")

    def test_echec_attendu_entree_trop_courte(self):
        """Une description trop courte doit échouer la validation HTTP 422."""
        reponse = client.post("/incident", json={"texte": "ok"})
        self.assertEqual(reponse.status_code, 422)

    def test_echec_attendu_question_hors_base(self):
        """Une question inconnue doit obtenir un refus lisible plutôt qu'une invention."""
        with patch("app.main.repondre_rag", return_value={"reponse":"Information insuffisante.","sources":[],"suffisant":False,"statut":"revue_humaine","score_top1":0.2,"seuil":0.4,"sources_invalides":0,"passages":[],"appel_llm":False}):
            reponse = client.post("/question", json={"question": "Quelle est la politique de télétravail ?"})
        self.assertEqual(reponse.status_code, 200)
        self.assertFalse(reponse.json()["suffisant"])
        self.assertEqual(reponse.json()["reponse"], "Information insuffisante.")

    def test_echec_attendu_faux_png(self):
        """Un exécutable renommé en PNG doit être rejeté avec le code HTTP 415."""
        reponse = client.post("/incident/image", files={"fichier": ("capture.png", b"MZ-faux-executable", "image/png")})
        self.assertEqual(reponse.status_code, 415)

    def test_reussite_image_png_valide(self):
        """Une capture PNG réelle doit franchir la vérification de type."""
        chemin = Path(__file__).resolve().parents[1] / "data" / "captures" / "I01.png"
        with chemin.open("rb") as fichier:
            reponse = client.post("/incident/image", files={"fichier": ("capture.png", fichier.read(), "image/png")})
        self.assertEqual(reponse.status_code, 200)

    def test_echec_attendu_image_trop_grande(self):
        """Une image au-dessus de la limite doit obtenir HTTP 413."""
        contenu = b"\x89PNG\r\n\x1a\n" + b"x" * (4 * 1024 * 1024)
        reponse = client.post("/incident/image", files={"fichier": ("grande.png", contenu, "image/png")})
        self.assertEqual(reponse.status_code, 413)

if __name__ == "__main__":
    unittest.main(verbosity=2)
