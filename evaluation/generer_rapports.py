"""Génère les deux PDF à partir du rapport Markdown avec ReportLab."""
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak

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
    elements = [Spacer(1, 45 * mm), Paragraph("FixIT AI", titre), Paragraph("Rapport pédagogique — version initiale", styles["Heading2"]), Spacer(1, 8 * mm), Paragraph("Projet de fin de module : assistant de diagnostic et de gestion d'incidents informatiques", corps), PageBreak()]
    for ligne in Path("docs/Rapport_FixIT_AI.md").read_text(encoding="utf-8").splitlines():
        texte = ligne.strip()
        if not texte or texte.startswith("|---"):
            continue
        if texte.startswith("# "):
            elements.append(Paragraph(escape(texte[2:]), styles["Heading1"]))
        elif texte.startswith("## "):
            elements.append(Paragraph(escape(texte[3:]), styles["Heading2"]))
        elif texte.startswith("| "):
            elements.append(Paragraph(escape(texte.replace("|", "  •  ")), corps))
        elif texte.startswith("- "):
            elements.append(Paragraph("• " + escape(texte[2:]), corps))
        else:
            elements.append(Paragraph(escape(texte.replace("**", "")), corps))
    SimpleDocTemplate("docs/Rapport_FixIT_AI.pdf", pagesize=A4, rightMargin=18*mm, leftMargin=18*mm, topMargin=18*mm, bottomMargin=20*mm).build(elements, onFirstPage=decorer, onLaterPages=decorer)

def construire_fiche():
    """Produit une fiche synthétique d'une page sans score simulé trompeur."""
    doc = SimpleDocTemplate("docs/Fiche_une_page.pdf", pagesize=A4, rightMargin=19*mm, leftMargin=19*mm, topMargin=16*mm, bottomMargin=16*mm)
    styles = getSampleStyleSheet()
    elements = [Paragraph("FixIT AI — fiche de synthèse", styles["Title"]), Spacer(1, 5*mm)]
    lignes = [
        ["Tâche / jeu", "Tri de 72 tickets synthétiques; 22 réseau, 20 logiciel, 16 matériel, 14 accès/sécurité."],
        ["Métrique décidée", "Macro-F1, car les classes sont déséquilibrées et doivent peser également."],
        ["Candidats évalués", "Aucun LLM réel. Heuristique locale uniquement en mode simulé."],
        ["Résultat", "Pas de décision de modèle. Les chiffres simulés ne sont pas représentatifs d'un LLM."],
        ["Seuil de refus", "Non mesuré : le module d'embeddings et la recherche sémantique restent à intégrer."],
        ["Étage faible", "À déterminer après évaluation réelle; aucun diagnostic multimodal chiffré."],
        ["Latence", "À mesurer sur 20 appels réels; aucune valeur inventée."],
        ["Risques", "Données synthétiques; ASR, vision et agent LLM absents; contrôle d'accès poste à renforcer."],
        ["Avant production", "Ajouter autorisation par utilisateur, audit, jeux réels annotés et évaluation contrôlée."],
    ]
    table = Table([[Paragraph(f"<b>{escape(a)}</b>", styles["BodyText"]), Paragraph(escape(b), styles["BodyText"])] for a,b in lignes], colWidths=[38*mm, 130*mm])
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(0,-1),colors.HexColor("#e8eef5")),("GRID",(0,0),(-1,-1),0.4,colors.grey),("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),6),("RIGHTPADDING",(0,0),(-1,-1),6),("TOPPADDING",(0,0),(-1,-1),7),("BOTTOMPADDING",(0,0),(-1,-1),7)]))
    elements.extend([table, Spacer(1, 6*mm), Paragraph("Mode simulé — résultats non représentatifs d'un vrai modèle. Relancer les expériences après implémentation du fournisseur Groq et vérification manuelle des données.", styles["BodyText"])])
    doc.build(elements)

if __name__ == "__main__":
    construire_rapport()
    construire_fiche()
