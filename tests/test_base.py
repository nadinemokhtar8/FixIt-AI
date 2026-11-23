"""Vérifie métriques, règles, validation des fichiers et jeux de données."""
import csv, json, unittest
from unittest.mock import patch
from pathlib import Path
from evaluation.metriques import accuracy, scores_par_classe, f1_macro, recall_at_k, mrr
from app.regles_metier import appliquer_regles
from app.validation_fichiers import valider
from evaluation.wer import normaliser, calculer
from evaluation.diagnostic import propagation, diagnostic
from app.schemas import IncidentEntree
from fastapi.testclient import TestClient
from app.main import app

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
    def test_wer_et_propagation(self):
        self.assertEqual(normaliser("J’ai payé 89 €"), "j ai payé 89 euros")
        self.assertAlmostEqual(calculer("ma facture de mars est de 89 euros", "ma facture de mars et de 89 euros merci")["wer"], 0.25)
        cases=propagation(["a","b","c","d"],["a","b","x","x"],["a","x","c","y"])
        self.assertEqual([len(v) for v in cases.values()],[1,1,1,1])
        self.assertEqual(sum(diagnostic([True,True,False,False],[True,False,True,False]).values()),4)
    def test_schemas_et_routes(self):
        with self.assertRaises(Exception): IncidentEntree(texte="x")
        client=TestClient(app)
        self.assertEqual(client.get('/sante').status_code,200)
        self.assertEqual(client.post('/incident',json={'texte':'ransomware chiffre les fichiers'}).json()['regle_appliquee'],'R-CRITIQUE')
        with patch('app.main.repondre_rag', return_value={'reponse':'Information insuffisante.','sources':[],'suffisant':False,'statut':'revue_humaine','score_top1':0.2,'seuil':0.4,'sources_invalides':0,'passages':[],'appel_llm':False}):
            self.assertEqual(client.post('/question',json={'question':'Quelle est la politique de télétravail ?'}).json()['suffisant'],False)
        self.assertEqual(client.post('/agent',json={'demande':'Consulte le poste PC1001'}).status_code,200)
        self.assertEqual(client.get('/docs').status_code,200)

if __name__ == "__main__": unittest.main()
