"""Tableaux 2x2 pour séparer les étages d'une chaîne."""

def diagnostic(trouves, justes):
    """Compte les quatre combinaisons recherche correcte et réponse correcte."""
    resultat={"ok":0,"generation_ratee":0,"juste_sans_le_bon_passage":0,"recherche_ratee":0}
    for trouve, juste in zip(trouves, justes):
        cle = "ok" if trouve and juste else ("generation_ratee" if trouve else ("juste_sans_le_bon_passage" if juste else "recherche_ratee"))
        resultat[cle]+=1
    return resultat

def propagation(vrais, texte, voix):
    """Compare le tri texte et le tri après transcription en quatre cases."""
    resultat={"conserve":[],"perdu":[],"gagne":[],"deux_faux":[]}
    for i,(v,t,a) in enumerate(zip(vrais,texte,voix)):
        if t==v and a==v: cle="conserve"
        elif t==v: cle="perdu"
        elif a==v: cle="gagne"
        else: cle="deux_faux"
        resultat[cle].append(i)
    return resultat
