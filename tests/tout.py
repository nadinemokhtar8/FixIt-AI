"""Lance les tests unitaires avec unittest, sans accès réseau."""
import unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

if __name__ == "__main__":
    resultat = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.discover("tests"))
    echecs = len(resultat.failures) + len(resultat.errors)
    reussis = resultat.testsRun - echecs - len(resultat.skipped)
    print(f"{reussis}/{resultat.testsRun} tests réussis; {len(resultat.skipped)} ignoré(s)")
    raise SystemExit(not resultat.wasSuccessful())
