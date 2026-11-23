"""Lance les tests unitaires avec unittest, sans accès réseau."""
import unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

if __name__ == "__main__":
    resultat = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.discover("tests"))
    echecs = len(resultat.failures) + len(resultat.errors)
    print(f"{resultat.testsRun - echecs}/{resultat.testsRun} tests réussis")
    raise SystemExit(not resultat.wasSuccessful())
