from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, HRFlowable, ListFlowable, ListItem
)


def generate_pdf(structured_content: dict, output_path: str = "output.pdf"):
    """
    Takes a structured dict (title, sections with heading+body)
    and generates a clean PDF at output_path.

    structured_content format:
    {
        "title": "...",
        "sections": [
            {"heading": "Introduction", "body": "..."},
            {"heading": "Main Concepts", "body": "..."},
            ...
        ],
        "sources": ["url1", "url2", ...]
    }
    """

    # --- Page setup ---
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm
    )

    # --- Style definitions ---
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Title"],
        fontSize=20,
        textColor=colors.HexColor("#1a1a2e"),
        spaceAfter=12
    )

    heading_style = ParagraphStyle(
        "CustomHeading",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#16213e"),
        spaceBefore=14,
        spaceAfter=6
    )

    body_style = ParagraphStyle(
        "CustomBody",
        parent=styles["Normal"],
        fontSize=10.5,
        leading=16,           # line spacing
        spaceAfter=8,
        textColor=colors.HexColor("#2d2d2d")
    )

    source_style = ParagraphStyle(
        "SourceStyle",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#555555"),
        spaceAfter=4
    )

    # --- Build content list (ReportLab flowables) ---
    story = []

    # Title
    story.append(Paragraph(structured_content["title"], title_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#1a1a2e")))
    story.append(Spacer(1, 0.4 * cm))

    # Sections
    for section in structured_content.get("sections", []):
        story.append(Paragraph(section["heading"], heading_style))

        # Body can be multi-line; split on \n for point-wise rendering
        lines = section["body"].strip().split("\n")
        for line in lines:
            line = line.strip()
            if not line:
                continue
            # Lines starting with "- " or "• " become bullet points
            if line.startswith("- ") or line.startswith("• "):
                clean = line.lstrip("-•").strip()
                story.append(
                    ListFlowable(
                        [ListItem(Paragraph(clean, body_style), bulletColor=colors.HexColor("#1a1a2e"))],
                        bulletType="bullet",
                        leftIndent=15
                    )
                )
            else:
                story.append(Paragraph(line, body_style))

        story.append(Spacer(1, 0.2 * cm))

    # Sources
    if structured_content.get("sources"):
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.gray))
        story.append(Spacer(1, 0.2 * cm))
        story.append(Paragraph("Sources", heading_style))
        for i, url in enumerate(structured_content["sources"], 1):
            story.append(Paragraph(f"{i}. {url}", source_style))

    # Build PDF
    doc.build(story)
    print(f"[PDF] Saved to: {output_path}")