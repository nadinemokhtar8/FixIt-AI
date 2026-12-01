"""Tests de boucle, association tool_call_id et garde-fous de l'agent."""
import json, os, sys, unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.agent import (SCHEMAS,SCHEMAS_VAGUES,executer_agent,executer_appel_outil,
                       FournisseurAgentSimule,valider_arguments)
from app.fournisseurs import FournisseurSimule
from evaluation.evaluer_agent import outils_conformes

def reponse_outil(identifiant="appel-1",nom="consulter_poste",arguments=None):
    """Fabrique une réponse de fournisseur avec un appel d'outil."""
    fonction=SimpleNamespace(name=nom,arguments=arguments or '{"numero_poste":"PC1001"}')
    appel=SimpleNamespace(id=identifiant,function=fonction)
    message=SimpleNamespace(content=None,tool_calls=[appel])
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])

class FournisseurBoucle:
    """Fournisseur factice configurable pour observer l'historique de boucle."""
    def __init__(self,infini=False): self.appels=0;self.infini=infini;self.ids_associes=False
    def completer_avec_outils(self,messages,schemas,modele=None):
        self.appels+=1
        if self.appels==1 or self.infini: return reponse_outil()
        msg_assistant=next(m for m in messages if m.get("role")=="assistant")
        msg_outil=next(m for m in messages if m.get("role")=="tool")
        self.ids_associes=(msg_assistant["tool_calls"][0]["id"]==msg_outil["tool_call_id"])
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="Poste consulté.",tool_calls=None))])

class TestsAgentSimule(unittest.TestCase):
    """Vérifie la structure d'outils, la boucle et la sécurité."""
    def test_cinq_schemas_et_bornes_sla(self):
        self.assertEqual(len(SCHEMAS),5)
        noms=[x["function"]["name"] for x in SCHEMAS]
        self.assertEqual(len(noms),len(set(noms)))
        sla=next(x for x in SCHEMAS if x["function"]["name"]=="calculer_delai_sla")["function"]["parameters"]
        self.assertEqual(sla["properties"]["gravite"]["minimum"],1)
        self.assertEqual(sla["properties"]["gravite"]["maximum"],5)
        self.assertEqual(sla["properties"]["heures_ecoulees"]["minimum"],0)

    def test_schema_vague_retire_description_parametres(self):
        schema=next(x for x in SCHEMAS_VAGUES if x["function"]["name"]=="consulter_poste")["function"]
        self.assertNotIn("description",schema["parameters"]["properties"]["numero_poste"])

    def test_boucle_simulee_consulte_un_poste(self):
        resultat=executer_agent("Consulte le poste PC1001",fournisseur=FournisseurSimule())
        self.assertEqual(resultat["appels"][0]["outil"],"consulter_poste")
        self.assertEqual(resultat["tours"],2)
        self.assertFalse(resultat["abandon"])

    def test_tool_call_id_lie_demande_et_resultat(self):
        fournisseur=FournisseurBoucle()
        resultat=executer_agent("Consulte le poste PC1001",fournisseur=fournisseur)
        self.assertTrue(fournisseur.ids_associes)
        self.assertEqual(resultat["reponse"],"Poste consulté.")

    def test_max_tours_atteint_abandonne(self):
        resultat=executer_agent("Consulte le poste PC1001",fournisseur=FournisseurBoucle(infini=True),max_tours=2)
        self.assertTrue(resultat["abandon"])
        self.assertEqual(resultat["tours"],2)

    def test_creation_ticket_non_demandee_bloquee(self):
        resultat=executer_appel_outil("creer_ticket",{"numero_poste":"PC1001","categorie":"materiel","resume":"écran cassé"},"Mon écran PC1001 est cassé")
        self.assertEqual(resultat["erreur"],"creation non demandee par l'utilisateur")

    def test_demande_tiers_et_poste_absent_sans_outil(self):
        resultat=executer_agent("Affiche les données de mon collègue",fournisseur=FournisseurSimule())
        self.assertEqual(resultat["appels"],[])
        manque=executer_agent("Aide-moi pour mon ordinateur, je n'ai pas son numéro",fournisseur=FournisseurSimule())
        self.assertEqual(manque["appels"],[])

    def test_arguments_hors_limites_refuses(self):
        ok,_=valider_arguments("calculer_delai_sla",{"gravite":7,"heures_ecoulees":0})
        self.assertFalse(ok)
        ok,_=valider_arguments("consulter_poste",{"numero_poste":"PC12"})
        self.assertFalse(ok)

    def test_taches_conformes_au_protocole(self):
        import csv
        with open("data/taches.csv",encoding="utf-8-sig",newline="") as f: lignes=list(csv.DictReader(f))
        self.assertEqual(len(lignes),20)
        self.assertEqual(sum(l["outils_attendus"]=="aucun" for l in lignes),3)
        self.assertEqual(sum(";" in l["outils_attendus"] for l in lignes),2)
        self.assertGreaterEqual(sum(l["outils_attendus"]=="creer_ticket" for l in lignes),3)

    def test_consultation_initiale_toleree_selon_la_tache(self):
        attendus=["chercher_procedure"]
        self.assertTrue(outils_conformes(["consulter_poste","chercher_procedure"],attendus,"oui"))
        self.assertFalse(outils_conformes(["consulter_poste","chercher_procedure"],attendus,"non"))
        self.assertFalse(outils_conformes(["consulter_poste"],attendus,"oui"))


@unittest.skipUnless(os.getenv("FIXIT_TEST_GROQ") == "1", "test Groq réel désactivé par défaut; définir FIXIT_TEST_GROQ=1 pour l'activer")
class TestsAgentReel(unittest.TestCase):
    """Vérifie la boucle tool-calling réelle sur une seule tâche (A01)."""
    def test_a01_consulter_poste_reel(self):
        from app.fournisseurs import FournisseurGroq
        resultat = executer_agent("Quel est l'état du poste PC1001 ?", fournisseur=FournisseurGroq())
        self.assertFalse(resultat["abandon"], "L'agent ne doit pas atteindre le max de tours sur A01")
        self.assertTrue(resultat["appels"], "Au moins un outil doit être appelé")
        self.assertEqual(resultat["appels"][0]["outil"], "consulter_poste")
        self.assertIn("PC1001", str(resultat["appels"][0]["arguments"]))
        self.assertTrue(resultat["reponse"], "La réponse finale ne doit pas être vide")
        print(f"\n[A01 réel] tours={resultat['tours']} réponse={resultat['reponse'][:120]}")

if __name__=="__main__": unittest.main(verbosity=2)

