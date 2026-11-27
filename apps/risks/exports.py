import csv

from django.http import HttpResponse

from .models import Risk

REGISTER_COLUMNS = [
    ("risk_id", "Risk ID"),
    ("title", "Risk title"),
    ("description", "Description"),
    ("category", "Category"),
    ("subcategory", "Subcategory"),
    ("date_identified", "Date identified"),
    ("identified_by", "Identified by"),
    ("likelihood", "Likelihood"),
    ("impact", "Impact"),
    ("inherent_score", "Inherent score"),
    ("inherent_rating", "Inherent rating"),
    ("existing_controls", "Existing controls"),
    ("residual_likelihood", "Residual likelihood"),
    ("residual_impact", "Residual impact"),
    ("residual_score", "Residual score"),
    ("residual_rating", "Residual rating"),
    ("owner", "Risk owner"),
    ("action_owner", "Action owner"),
    ("treatment", "Treatment strategy"),
    ("status", "Status"),
    ("target_resolution_date", "Target resolution"),
    ("next_review_date", "Next review"),
    ("review_frequency", "Review frequency"),
    ("business_impact", "Business impact"),
    ("regulatory_relevance", "Regulatory relevance"),
    ("affected_assets", "Affected assets / services"),
    ("comments", "Comments"),
]


def _row(risk: Risk):
    return [
        risk.risk_id,
        risk.title,
        risk.description,
        risk.category.name,
        risk.subcategory.name if risk.subcategory else "",
        risk.date_identified.strftime("%Y-%m-%d") if risk.date_identified else "",
        str(risk.identified_by) if risk.identified_by else "",
        risk.likelihood,
        risk.impact,
        risk.inherent_score,
        risk.inherent_rating,
        risk.existing_controls,
        risk.effective_residual[0],
        risk.effective_residual[1],
        risk.residual_score,
        risk.residual_rating,
        str(risk.owner),
        str(risk.action_owner) if risk.action_owner else "",
        risk.treatment,
        risk.status,
        risk.target_resolution_date.strftime("%Y-%m-%d") if risk.target_resolution_date else "",
        risk.next_review_date.strftime("%Y-%m-%d") if risk.next_review_date else "",
        risk.review_frequency,
        risk.business_impact,
        "Yes" if risk.regulatory_relevance else "No",
        ", ".join(a.name for a in risk.assets.all()),
        risk.comments,
    ]


def csv_response(queryset, filename="risk-register"):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}.csv"'
    writer = csv.writer(response)
    writer.writerow([label for _, label in REGISTER_COLUMNS])
    for risk in queryset.prefetch_related("assets"):
        writer.writerow(_row(risk))
    return response


def xlsx_response(queryset, filename="risk-register"):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "Risk Register"
    header_fill = PatternFill("solid", fgColor="0F2A4A")
    header_font = Font(color="FFFFFF", bold=True)
    ws.append([label for _, label in REGISTER_COLUMNS])
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(vertical="center")
    for risk in queryset.prefetch_related("assets"):
        ws.append(_row(risk))
    widths = [12, 40, 50, 26, 22, 14, 18, 10, 10, 12, 14, 40, 12, 12, 12, 14, 20, 20, 14, 14, 16, 14, 14, 40, 12, 30, 40]
    for idx, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = width
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}.xlsx"'
    wb.save(response)
    return response
