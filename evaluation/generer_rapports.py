"""Génère les deux PDF à partir du rapport Markdown avec ReportLab."""
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Preformatted

def decorer(canvas, document):
    """Ajoute un pied de page et un numéro sur chaque page du rapport."""
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.drawString(18 * mm, 12 * mm, "FixIT AI — prototype pédagogique")
    canvas.drawRightString(192 * mm, 12 * mm, f"Page {document.page}")
    canvas.restoreState()

def construire_rapport():
    """Convertit le Markdown de rapport en un PDF lisible et paginé."""
    styles = getSampleStyleSheet()
    corps = ParagraphStyle("CorpsFR", parent=styles["BodyText"], fontName="Helvetica", fontSize=9, leading=12, spaceAfter=5)
    titre = ParagraphStyle("TitreFR", parent=styles["Title"], alignment=TA_CENTER, fontSize=23, leading=28)
    styles["Heading3"].spaceBefore = 8
    code_style = ParagraphStyle("Code", parent=corps, fontName="Courier", fontSize=7.5, leading=9, backColor=colors.HexColor("#f1f3f5"), leftIndent=5, rightIndent=5)
    elements = [Spacer(1, 45 * mm), Paragraph("FixIT AI", titre), Paragraph("Rapport pédagogique — état mesuré", styles["Heading2"]), Spacer(1, 8 * mm), Paragraph("Projet de fin de module : assistant de diagnostic et de gestion d'incidents informatiques", corps), PageBreak()]
    lignes = Path("docs/Rapport_FixIT_AI.md").read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lignes):
        texte = lignes[i].strip()
        if not texte:
            i += 1
        elif texte.startswith("```"):
            i += 1
            bloc = []
            while i < len(lignes) and not lignes[i].strip().startswith("```"):
                bloc.append(lignes[i])
                i += 1
            elements.append(Preformatted("\n".join(bloc), code_style))
            i += 1
        elif texte.startswith("|"):
            lignes_table = []
            while i < len(lignes) and lignes[i].strip().startswith("|"):
                cellules = [c.strip() for c in lignes[i].strip().strip("|").split("|")]
                if not all(set(c) <= set(":- ") for c in cellules):
                    lignes_table.append([Paragraph(escape(c.replace("**", "").replace("`", "")), corps) for c in cellules])
                i += 1
            if lignes_table:
                colonnes = len(lignes_table[0])
                tableau = Table(lignes_table, colWidths=[174 * mm / colonnes] * colonnes, repeatRows=1, hAlign="LEFT")
                tableau.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#dce6f1")),("GRID",(0,0),(-1,-1),0.35,colors.grey),("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),4),("RIGHTPADDING",(0,0),(-1,-1),4),("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4)]))
                elements.extend([Spacer(1, 2 * mm), tableau, Spacer(1, 3 * mm)])
        elif texte.startswith("### "):
            elements.append(Paragraph(escape(texte[4:]), styles["Heading3"]))
            i += 1
        elif texte.startswith("## "):
            elements.append(Paragraph(escape(texte[3:]), styles["Heading2"]))
            i += 1
        elif texte.startswith("# "):
            elements.append(Paragraph(escape(texte[2:]), styles["Heading1"]))
            i += 1
        elif texte.startswith("- "):
            elements.append(Paragraph("• " + escape(texte[2:].replace("**", "").replace("`", "")), corps))
            i += 1
        else:
            elements.append(Paragraph(escape(texte.replace("**", "").replace("`", "")), corps))
            i += 1
    SimpleDocTemplate("docs/Rapport_FixIT_AI.pdf", pagesize=A4, rightMargin=18*mm, leftMargin=18*mm, topMargin=18*mm, bottomMargin=20*mm).build(elements, onFirstPage=decorer, onLaterPages=decorer)

def construire_fiche():
    """Produit une fiche synthétique d'une page sans score simulé trompeur."""
    doc = SimpleDocTemplate("docs/Fiche_une_page.pdf", pagesize=A4, rightMargin=19*mm, leftMargin=19*mm, topMargin=16*mm, bottomMargin=16*mm)
    styles = getSampleStyleSheet()
    elements = [Paragraph("FixIT AI — fiche de synthèse", styles["Title"]), Spacer(1, 5*mm)]
    lignes = [
        ["Tâche / jeu", "Tri de 72 tickets synthétiques; 22 réseau, 20 logiciel, 16 matériel, 14 accès/sécurité."],
        ["Métriques décidées", "Macro-F1 pour le tri; Recall@3 et MRR pour la recherche documentaire; bons_outils et taches_reussies pour l'agent."],
        ["Classificateur simulé", "Heuristique locale uniquement; chiffres non représentatifs d'un vrai modèle."],
        ["Classificateur réel (Groq)", "qwen/qwen3.8-27b sur 72 tickets : accuracy 95,8 % (69/72), macro-F1 0,956. 3 erreurs, 0 invalides."],
        ["Seuil de refus RAG", "0,35 (MiniLM), calibré sur 18 questions distinctes; test : 0 refus à tort / 36 réponses et 7/8 refus hors base."],
        ["Recherche RAG", "Recall@3 = 0,806 (29/36 passages attendus dans les 3 premiers); MRR = 0,689."],
        ["Comparaison embedding", "MiniLM vs MPNet : 0 question d'écart au Recall@3; aucune différence mesurable selon la règle des 5."],
        ["Agent LLM — qwen_precis", "19/20 bons outils, 17/20 tâches après rescoring documenté (score historique 7/20), 3/3 cas sécurité refusés, 0 abandon."],
        ["Agent LLM — qwen_vague", "19/20 bons outils après tolérance A08, 17/20 tâches après rescoring (historique 6/20), 1 abandon (A20)."],
        ["Comparaison agent", "Qwen précis 17/20, GPT-OSS précis 13/20 après rescoring (historique 7/20 et 3/20); écart 4 < 5, pas de gagnant démontré."],
        ["Génération RAG", "Tous les faits : 22/36 avec procédures (historique 14/36), 3/36 sans (historique 0/36); rescoring des mêmes sorties."],
        ["Diagnostic RAG 2×2", "Top 3 et réponse corrects : 21; source trouvée/réponse fausse : 8; source manquée/réponse juste : 1; deux échecs : 6."],
        ["Latence", "Classificateur ~1 s/ticket. Agent médiane 18 s (precis) / 15 s (vague). RAG réel médiane ~9 s/question."],
        ["Risques", "Données synthétiques; aucun benchmark ASR/vision; contrôle d'accès poste à renforcer."],
        ["Avant production", "Ajouter autorisation par utilisateur, audit, jeux réels annotés et évaluation contrôlée."],
    ]
    table = Table([[Paragraph(f"<b>{escape(a)}</b>", styles["BodyText"]), Paragraph(escape(b), styles["BodyText"])] for a,b in lignes], colWidths=[38*mm, 130*mm])
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(0,-1),colors.HexColor("#e8eef5")),("GRID",(0,0),(-1,-1),0.4,colors.grey),("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),6),("RIGHTPADDING",(0,0),(-1,-1),6),("TOPPADDING",(0,0),(-1,-1),7),("BOTTOMPADDING",(0,0),(-1,-1),7)]))
    elements.extend([table, Spacer(1, 6*mm), Paragraph("Les appels Groq sont ceux déjà enregistrés. Les scores d'agent et de génération RAG ont été rescored sur les mêmes traces, sans nouvel appel modèle; voir docs/Rescoring.md et les JSON suffixés _rescore. Le benchmark de latence de 20 appels n'a été lancé qu'en mode simulé, non représentatif. Les données restent synthétiques; résultats à confirmer sur des jeux réels.", styles["BodyText"])])
    doc.build(elements)

if __name__ == "__main__":
    construire_rapport()
    construire_fiche()
