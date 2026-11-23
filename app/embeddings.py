"""Calcul optionnel d'embeddings locaux avec FastEmbed."""
import numpy as np
_encodeurs = {}

def encoder(textes, modele="minilm"):
    """Encode des textes en vecteurs unitaires avec le même modèle d'index."""
    from fastembed import TextEmbedding
    identifiant = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2" if modele == "minilm" else "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
    if identifiant not in _encodeurs:
        _encodeurs[identifiant] = TextEmbedding(model_name=identifiant)
    encodeur = _encodeurs[identifiant]
    vecteurs = np.array(list(encodeur.embed(textes)), dtype=float)
    normes = np.linalg.norm(vecteurs, axis=1, keepdims=True)
    return vecteurs / np.where(normes == 0, 1, normes)
