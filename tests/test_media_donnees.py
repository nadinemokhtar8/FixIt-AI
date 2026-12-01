"""Contrôle la cohérence des manifestes média sans appeler de modèle distant."""
import csv
import unittest
from pathlib import Path

from app.validation_fichiers import valider


RACINE = Path(__file__).resolve().parents[1]


def lire_csv(nom):
    """Charge un manifeste UTF-8 sous forme de dictionnaires."""
    with (RACINE / "data" / nom).open(encoding="utf-8-sig", newline="") as fichier:
        return list(csv.DictReader(fichier))


class TestsDonneesMedia(unittest.TestCase):
    """Vérifie les vingt images, les vingt métadonnées audio et les rejets HTTP."""
    def test_20_captures_presentes_et_signature_png_acceptee(self):
        lignes = lire_csv("images.csv")
        self.assertEqual(len(lignes), 20)
        self.assertEqual(len({ligne["id"] for ligne in lignes}), 20)
        for ligne in lignes:
            chemin = (RACINE / ligne["fichier"]).resolve()
            self.assertTrue(chemin.is_relative_to(RACINE))
            self.assertTrue(chemin.is_file(), f"Capture absente: {ligne['fichier']}")
            self.assertEqual(valider(chemin.read_bytes(), "image/", 4 * 1024 * 1024), 200)

    def test_manifestes_audio_coherents_avec_le_degre_de_generation(self):
        lignes = lire_csv("messages.csv")
        self.assertEqual(len(lignes), 20)
        images = lire_csv("images.csv")
        self.assertEqual(len(images), 20)
        self.assertEqual([ligne["categorie"] for ligne in images],
                         [ligne["categorie"] for ligne in lignes])
        self.assertEqual([ligne["texte_visible"] for ligne in images],
                         [ligne["texte_oral"] for ligne in lignes])
        renseignes = [ligne for ligne in lignes if ligne["fichier"]]
        self.assertIn(len(renseignes), (0, 20), "La génération audio doit être complète ou absente, jamais partielle.")
        for ligne in lignes:
            self.assertTrue(ligne["texte_oral"].strip())
            if not ligne["fichier"]:
                self.assertIn("non générée", ligne["voix"].lower())
                continue
            chemin = (RACINE / ligne["fichier"]).resolve()
            self.assertTrue(chemin.is_relative_to(RACINE))
            self.assertTrue(chemin.is_file(), f"Audio absent: {ligne['fichier']}")
            self.assertEqual(valider(chemin.read_bytes(), "audio/", 25 * 1024 * 1024), 200)

    def test_rejets_413_415_422_couverts_par_le_validateur(self):
        self.assertEqual(valider(b"", "image/", 4), 422)
        self.assertEqual(valider(b"MZ-faux-png", "image/", 100), 415)
        self.assertEqual(valider(b"\x89PNG\r\n\x1a\n" + b"x" * 8, "image/", 8), 413)
        self.assertEqual(valider(b"", "audio/", 4), 422)
        self.assertEqual(valider(b"MZ-faux-audio", "audio/", 100), 415)
        self.assertEqual(valider(b"RIFF0000WAVEdata", "audio/", 8), 413)


if __name__ == "__main__":
    unittest.main(verbosity=2)
