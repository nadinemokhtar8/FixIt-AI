"""Métriques de classification implémentées avec la bibliothèque standard."""

def accuracy(vrais, predits):
    """Calcule la proportion de prédictions identiques aux étiquettes."""
    return sum(v == p for v, p in zip(vrais, predits)) / len(vrais) if vrais else 0.0

def scores_par_classe(vrais, predits, classes):
    """Calcule précision, rappel et F1 séparément pour chaque classe."""
    resultat = {}
    for c in classes:
        vp = sum(v == c and p == c for v, p in zip(vrais, predits))
        fp = sum(v != c and p == c for v, p in zip(vrais, predits))
        fn = sum(v == c and p != c for v, p in zip(vrais, predits))
        precision = vp / (vp + fp) if vp + fp else 0.0
        rappel = vp / (vp + fn) if vp + fn else 0.0
        f1 = 2 * precision * rappel / (precision + rappel) if precision + rappel else 0.0
        resultat[c] = {"precision": precision, "recall": rappel, "f1": f1, "support": vp + fn}
    return resultat

def f1_macro(scores):
    """Moyenne le F1 des catégories avec un poids égal."""
    return sum(x["f1"] for x in scores.values()) / len(scores) if scores else 0.0

def taux_invalides(predits):
    """Compte la proportion de sorties invalides."""
    return sum(p == "invalide" for p in predits) / len(predits) if predits else 0.0

def matrice_confusion(vrais, predits, classes):
    """Construit la matrice avec vérité en lignes et prédiction en colonnes."""
    colonnes = list(classes) + ["invalide"]
    return {v: {p: sum(a == v and b == p for a, b in zip(vrais, predits)) for p in colonnes} for v in classes}

def recall_at_k(attendus, trouves, k):
    """Mesure la part des questions dont un passage attendu apparaît dans k résultats."""
    return sum(bool(set(a) & set(t[:k])) for a, t in zip(attendus, trouves)) / len(attendus) if attendus else 0.0

def mrr(attendus, trouves):
    """Moyenne l'inverse du rang du premier passage attendu."""
    scores = []
    for a, t in zip(attendus, trouves):
        rangs = [i + 1 for i, passage in enumerate(t) if passage in a]
        scores.append(1 / min(rangs) if rangs else 0.0)
    return sum(scores) / len(scores) if scores else 0.0
