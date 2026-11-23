"""Validation de taille et de signature réelle des fichiers téléversés."""
SIGNATURES = {"image/png": b"\x89PNG\r\n\x1a\n", "image/jpeg": b"\xff\xd8\xff", "audio/mpeg": b"ID3", "audio/ogg": b"OggS", "audio/flac": b"fLaC"}

def valider(contenu, type_demande, limite):
    """Renvoie le code HTTP attendu d'après le contenu, jamais l'extension."""
    if not contenu:
        return 422
    if len(contenu) > limite:
        return 413
    if not any(contenu.startswith(signature) and mime.startswith(type_demande) for mime, signature in SIGNATURES.items()):
        return 415
    return 200
