"""Découpe les procédures Markdown en passages de niveau titre H2."""
import re
from pathlib import Path

def decouper(dossier):
    """Renvoie les passages avec identifiant, fichier, titre et contenu."""
    passages=[]
    for chemin in sorted(Path(dossier).glob("*.md")):
        contenu=chemin.read_text(encoding="utf-8")
        blocs=re.split(r"(?m)^##\s+", contenu)
        for bloc in blocs[1:]:
            titre, _, texte=bloc.partition("\n")
            passages.append({"id":f"P{len(passages)+1:02d}","source":chemin.name,"titre":titre.strip(),"texte":texte.strip()})
    return passages
