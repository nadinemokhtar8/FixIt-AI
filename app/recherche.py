"""Classement des passages par similarité cosinus."""
import numpy as np

def chercher(vecteur_question, index, k=3):
    """Renvoie les positions et scores des k passages les plus proches."""
    scores = index @ vecteur_question
    positions = np.argsort(scores)[::-1][:k]
    return positions.tolist(), scores[positions].tolist()
