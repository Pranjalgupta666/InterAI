"""Generate a resume PDF from structured data using ReportLab - free and
open-source, no paid document-generation service involved."""
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, ListFlowable, ListItem
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle


def generate_resume_pdf(output_path: str, data: dict) -> str:
    doc = SimpleDocTemplate(
        output_path, pagesize=letter,
        leftMargin=0.7 * inch, rightMargin=0.7 * inch,
        topMargin=0.6 * inch, bottomMargin=0.6 * inch,
    )
    styles = getSampleStyleSheet()

    name_style = ParagraphStyle(
        "Name", parent=styles["Title"], fontSize=20, spaceAfter=2, textColor=colors.HexColor("#1a1a1a")
    )
    contact_style = ParagraphStyle(
        "Contact", parent=styles["Normal"], fontSize=10, textColor=colors.HexColor("#555555")
    )
    heading_style = ParagraphStyle(
        "SectionHeading", parent=styles["Heading2"], fontSize=13,
        spaceBefore=12, spaceAfter=4, textColor=colors.HexColor("#1a1a1a"),
        borderWidth=0, borderColor=colors.HexColor("#cccccc"),
    )
    body_style = ParagraphStyle("Body", parent=styles["Normal"], fontSize=10.5, leading=14)

    story = []

    story.append(Paragraph(data.get("full_name", ""), name_style))
    contact_bits = [data.get("email", ""), data.get("phone", "")]
    story.append(Paragraph(" | ".join([c for c in contact_bits if c]), contact_style))
    story.append(Spacer(1, 10))

    if data.get("summary"):
        story.append(Paragraph("Summary", heading_style))
        story.append(Paragraph(data["summary"], body_style))

    if data.get("skills"):
        story.append(Paragraph("Skills", heading_style))
        story.append(Paragraph(", ".join(data["skills"]), body_style))

    if data.get("experience"):
        story.append(Paragraph("Experience", heading_style))
        for exp in data["experience"]:
            title_line = f"<b>{exp.get('title', '')}</b> - {exp.get('company', '')} ({exp.get('duration', '')})"
            story.append(Paragraph(title_line, body_style))
            bullets = exp.get("bullets", [])
            if bullets:
                story.append(ListFlowable(
                    [ListItem(Paragraph(b, body_style)) for b in bullets],
                    bulletType="bullet", leftIndent=16,
                ))
            story.append(Spacer(1, 6))

    if data.get("projects"):
        story.append(Paragraph("Projects", heading_style))
        for proj in data["projects"]:
            story.append(Paragraph(f"<b>{proj.get('name', '')}</b>", body_style))
            if proj.get("description"):
                story.append(Paragraph(proj["description"], body_style))
            story.append(Spacer(1, 6))

    if data.get("education"):
        story.append(Paragraph("Education", heading_style))
        for edu in data["education"]:
            line = f"<b>{edu.get('degree', '')}</b> - {edu.get('school', '')} ({edu.get('year', '')})"
            story.append(Paragraph(line, body_style))

    doc.build(story)
    return output_path
