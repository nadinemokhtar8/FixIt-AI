"""Validation de taille et de signature réelle des fichiers téléversés."""
SIGNATURES = {"image/png": b"\x89PNG\r\n\x1a\n", "image/jpeg": b"\xff\xd8\xff", "audio/mpeg": b"ID3", "audio/ogg": b"OggS", "audio/flac": b"fLaC"}

def valider(contenu, type_demande, limite):
    """Renvoie le code HTTP attendu d'après le contenu, jamais l'extension."""
    if not contenu:
        return 422
    if len(contenu) > limite:
        return 413
    mp3_frame = type_demande == "audio/" and len(contenu) >= 2 and contenu[0] == 0xff and contenu[1] & 0xe0 == 0xe0
    wav = type_demande == "audio/" and len(contenu) >= 12 and contenu[:4] == b"RIFF" and contenu[8:12] == b"WAVE"
    m4a = type_demande == "audio/" and len(contenu) >= 8 and contenu[4:8] == b"ftyp"
    if not (any(contenu.startswith(signature) and mime.startswith(type_demande) for mime, signature in SIGNATURES.items()) or mp3_frame or wav or m4a):
        return 415
    return 200
