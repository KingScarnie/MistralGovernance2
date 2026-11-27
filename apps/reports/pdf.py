"""PDF report builders (reportlab). Kept deliberately small and reusable."""
import io
from datetime import datetime

from django.http import HttpResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

NAVY = colors.HexColor("#0F2A4A")
MUTED = colors.HexColor("#64748b")


def _styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("rtitle", parent=base["Title"], fontSize=17, textColor=NAVY, spaceAfter=2),
        "meta": ParagraphStyle("rmeta", parent=base["Normal"], fontSize=8.5, textColor=MUTED),
        "h2": ParagraphStyle("rh2", parent=base["Heading2"], fontSize=12, textColor=NAVY, spaceBefore=10),
        "body": ParagraphStyle("rbody", parent=base["Normal"], fontSize=9, leading=13),
        "cell": ParagraphStyle("rcell", parent=base["Normal"], fontSize=7.5, leading=9.5),
    }


def pdf_response(context, title, filename, sections, table_data=None, table_widths=None, landscape_mode=False):
    """Build a styled PDF.

    sections: list of (heading, [lines]) rendered in order.
    table_data: optional (header_row, rows) appended as a table.
    """
    buffer = io.BytesIO()
    pagesize = landscape(A4) if landscape_mode else A4
    doc = SimpleDocTemplate(buffer, pagesize=pagesize, topMargin=16 * mm, bottomMargin=14 * mm,
                            leftMargin=14 * mm, rightMargin=14 * mm, title=title)
    styles = _styles()
    story = [Paragraph(title, styles["title"])]
    story.append(Paragraph(
        f"{context.get('org_name', '')} — {context.get('org_unit', '')} · "
        f"Generated {datetime.now().strftime('%d %B %Y %H:%M')}",
        styles["meta"],
    ))
    story.append(Spacer(1, 6 * mm))
    for heading, lines in sections:
        story.append(Paragraph(heading, styles["h2"]))
        for line in lines:
            story.append(Paragraph(line, styles["body"]))
        story.append(Spacer(1, 2 * mm))
    if table_data:
        header, rows = table_data
        wrapped = [[Paragraph(str(c), styles["cell"]) for c in row] for row in rows]
        table = Table([header] + wrapped, colWidths=table_widths, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, 0), 7.5),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#e2e8f0")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(table)
    doc.build(story)
    buffer.seek(0)
    response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{filename}.pdf"'
    return response
