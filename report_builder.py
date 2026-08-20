"""
REPORT_BUILDER.PY - ALERTO
============================
Génère le rapport bailleur (.docx) en 1 clic : texte et tableau NATIFS,
entièrement modifiables dans Word (pas de capture d'écran, pas d'image).
"""

from datetime import date
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH


STATUS_LABEL = {"ok": "Sous contrôle", "attention": "À surveiller", "critique": "Critique"}


def build_donor_report(project_name: str, project_owner: str, results: list,
                         ai_narrative: str | None, output_path: str):
    doc = Document()

    # Marges standard
    section = doc.sections[0]
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)

    doc.add_heading("Rapport de Suivi-Évaluation", level=0)

    p = doc.add_paragraph()
    p.add_run(f"Projet : {project_name}").bold = True
    doc.add_paragraph(f"Chef de projet : {project_owner}")
    doc.add_paragraph(f"Date du rapport : {date.today().strftime('%d/%m/%Y')}")
    doc.add_paragraph(
        "Généré automatiquement par ALERTO à partir des indicateurs de suivi."
    )

    doc.add_heading("1. Synthèse", level=1)
    if ai_narrative:
        doc.add_paragraph(ai_narrative)
    else:
        n_critique = sum(1 for r in results if r["status"] == "critique")
        n_attention = sum(1 for r in results if r["status"] == "attention")
        verbe_c = "est" if n_critique <= 1 else "sont"
        verbe_a = "nécessite" if n_attention <= 1 else "nécessitent"
        doc.add_paragraph(
            f"Sur {len(results)} indicateurs suivis, {n_critique} {verbe_c} en statut "
            f"critique et {n_attention} {verbe_a} une attention particulière. "
            f"Les détails figurent dans le tableau ci-dessous."
        )

    doc.add_heading("2. Tableau des indicateurs", level=1)
    table = doc.add_table(rows=1, cols=5)
    table.style = "Light Grid Accent 1"
    hdr = table.rows[0].cells
    for i, label in enumerate(["Indicateur", "Valeur actuelle", "Cible", "Tendance/semaine", "Statut"]):
        hdr[i].text = label
        hdr[i].paragraphs[0].runs[0].bold = True

    for r in results:
        row = table.add_row().cells
        row[0].text = r["name"]
        row[1].text = f"{r['current']} {r['unit']}"
        row[2].text = f"{r['target']} {r['unit']}"
        row[3].text = f"{r['trend_per_week']} {r['unit']}/sem"
        row[4].text = STATUS_LABEL[r["status"]]

    doc.add_heading("3. Points de vigilance", level=1)
    vigilance = [r for r in results if r["status"] != "ok"]
    if vigilance:
        for r in vigilance:
            bullet = doc.add_paragraph(style="List Bullet")
            txt = f"{r['name']} — statut {STATUS_LABEL[r['status']]}"
            if r["days_to_critical"] is not None:
                txt += f" (seuil critique atteint dans environ {r['days_to_critical']} jours au rythme actuel)"
            bullet.add_run(txt)
    else:
        doc.add_paragraph("Aucun point de vigilance identifié sur la période.")

    doc.add_heading("4. Recommandations", level=1)
    if vigilance:
        for r in vigilance:
            bullet = doc.add_paragraph(style="List Bullet")
            bullet.add_run(f"{r['name']} : action à planifier pour ramener l'indicateur vers sa cible.")
    else:
        doc.add_paragraph("Poursuivre le suivi selon le calendrier habituel.")

    footer = doc.add_paragraph()
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer.add_run("Document généré par ALERTO — Le GPS des projets")
    run.font.size = Pt(9)
    run.italic = True

    doc.save(output_path)
    return output_path
