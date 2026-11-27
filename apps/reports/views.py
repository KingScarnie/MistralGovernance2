from datetime import timedelta

import csv

from django.contrib.auth.decorators import login_required
from django.db import models
from django.db.models import Q
from django.db.models import Count
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from apps.actions.models import RemediationAction
from apps.core.models import OrganisationSettings, RiskCategory
from apps.dashboard.views import heatmap_grid
from apps.risks.exports import xlsx_response
from apps.risks.models import Risk

from .pdf import pdf_response

RATINGS = ["Low", "Medium", "High", "Critical"]


def _csv(rows, header, filename):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}.csv"'
    writer = csv.writer(response)
    writer.writerow(header)
    writer.writerows(rows)
    return response


def _org():
    return OrganisationSettings.load()


@login_required
def index(request):
    org = _org()
    active = Risk.objects.exclude(status=Risk.Status.CLOSED)
    context = {
        "cards": [
            {
                "title": "Risk register export",
                "description": "Full register with all fields, respecting current filters.",
                "links": [("risks:export_csv", "CSV"), ("risks:export_xlsx", "Excel")],
            },
            {
                "title": "Executive risk summary",
                "description": "One-page narrative for leadership with KPIs and top risks.",
                "links": [("reports:exec_summary", "View"), ("reports:exec_summary_pdf", "PDF")],
            },
            {
                "title": "Risk heatmap report",
                "description": "5x5 likelihood / impact matrix with residual risk counts.",
                "links": [("reports:heatmap_report", "View")],
            },
            {
                "title": "Risks by category",
                "description": "Distribution of open risks across categories.",
                "links": [("reports:by_category", "View"), ("reports:by_category_csv", "CSV")],
            },
            {
                "title": "Critical & high risks",
                "description": "Open risks rated High or Critical on residual score.",
                "links": [("reports:critical_high", "View"), ("reports:critical_high_csv", "CSV"), ("reports:critical_high_xlsx", "Excel")],
            },
            {
                "title": "Overdue remediation actions",
                "description": "Actions past their due date and not completed.",
                "links": [("reports:overdue_actions", "View"), ("reports:overdue_actions_csv", "CSV")],
            },
            {
                "title": "Inherent vs residual analysis",
                "description": "Effect of controls on residual risk levels.",
                "links": [("reports:inherent_residual", "View"), ("reports:inherent_residual_csv", "CSV")],
            },
        ],
        "counts": {
            "open_risks": active.count(),
            "critical_high": active.filter(residual_rating__in=["High", "Critical"]).count(),
            "overdue": RemediationAction.objects.filter(due_date__lt=timezone.localdate()).exclude(status="Completed").count(),
        },
    }
    return render(request, "reports/index.html", context)


@login_required
def exec_summary(request):
    org = _org()
    today = timezone.localdate()
    active = Risk.objects.exclude(status=Risk.Status.CLOSED).select_related("category", "owner")
    dist = {r["residual_rating"]: r["n"] for r in active.values("residual_rating").annotate(n=Count("id"))}
    top_risks = active.filter(residual_rating__in=["High", "Critical"]).order_by("-residual_score")[:10]
    overdue = RemediationAction.objects.filter(due_date__lt=today).exclude(status="Completed").select_related("risk", "owner")
    return render(request, "reports/exec_summary.html", {
        "kpis": {
            "open": active.count(),
            "critical": dist.get("Critical", 0),
            "high": dist.get("High", 0),
            "medium": dist.get("Medium", 0),
            "low": dist.get("Low", 0),
            "overdue": overdue.count(),
        },
        "top_risks": top_risks,
        "overdue": overdue[:10],
        "dist": dist,
    })


@login_required
def exec_summary_pdf(request):
    org = _org()
    today = timezone.localdate()
    active = Risk.objects.exclude(status=Risk.Status.CLOSED).select_related("category", "owner")
    dist = {r["residual_rating"]: r["n"] for r in active.values("residual_rating").annotate(n=Count("id"))}
    top = active.filter(residual_rating__in=["High", "Critical"]).order_by("-residual_score")[:10]
    overdue = RemediationAction.objects.filter(due_date__lt=today).exclude(status="Completed").select_related("risk")
    sections = [
        ("Executive summary", [
            f"There are currently <b>{active.count()}</b> open IT risks. "
            f"<b>{dist.get('Critical', 0)}</b> are rated Critical and <b>{dist.get('High', 0)}</b> High on a residual basis. "
            f"<b>{overdue.count()}</b> remediation actions are overdue.",
            "Ratings use the organisation's configured 5x5 scoring matrix (likelihood x impact, 1-25).",
        ]),
        ("Top residual risks", [f"{r.risk_id} — {r.title} (score {r.residual_score}, owner {r.owner})" for r in top] or ["None."]),
        ("Overdue remediation actions", [f"{a.action_id} — {a.description[:100]} ({a.risk.risk_id}, due {a.due_date})" for a in overdue[:10]] or ["None."]),
    ]
    header = ["ID", "Title", "Category", "Owner", "Score", "Rating"]
    rows = [[r.risk_id, r.title[:60], r.category.name, str(r.owner), r.residual_score, r.residual_rating] for r in top]
    widths = [35, 230, 90, 80, 35, 45]
    return pdf_response(
        {"org_name": org.org_name, "org_unit": org.org_unit},
        "Executive Risk Summary", "executive-risk-summary", sections,
        table_data=(header, rows), table_widths=widths,
    )


@login_required
def heatmap_report(request):
    org = _org()
    return render(request, "reports/heatmap_report.html", {
        "heatmap": heatmap_grid(org),
        "open_count": Risk.objects.exclude(status=Risk.Status.CLOSED).count(),
    })


@login_required
def by_category(request):
    today = timezone.localdate()
    stats = (
        Risk.objects.exclude(status=Risk.Status.CLOSED)
        .values("category__name", "category__colour")
        .annotate(
            total=Count("id"),
            critical=Count("id", filter=Q(residual_rating="Critical")),
            high=Count("id", filter=Q(residual_rating="High")),
            medium=Count("id", filter=Q(residual_rating="Medium")),
            low=Count("id", filter=Q(residual_rating="Low")),
            overdue=Count(
                "actions",
                filter=Q(actions__due_date__lt=today) & ~Q(actions__status="Completed"),
                distinct=True,
            ),
        )
        .order_by("-total")
    )
    return render(request, "reports/by_category.html", {"stats": stats})


def by_category_csv(request):
    stats = (
        Risk.objects.exclude(status=Risk.Status.CLOSED)
        .values("category__name")
        .annotate(
            total=Count("id"),
            critical=Count("id", filter=Q(residual_rating="Critical")),
            high=Count("id", filter=Q(residual_rating="High")),
            medium=Count("id", filter=Q(residual_rating="Medium")),
            low=Count("id", filter=Q(residual_rating="Low")),
        )
        .order_by("-total")
    )
    rows = [[s["category__name"], s["total"], s["critical"], s["high"], s["medium"], s["low"]] for s in stats]
    return _csv(rows, ["Category", "Open risks", "Critical", "High", "Medium", "Low"], "risks-by-category")


def _critical_high_qs():
    return (
        Risk.objects.exclude(status=Risk.Status.CLOSED)
        .filter(residual_rating__in=["High", "Critical"])
        .select_related("category", "owner")
        .order_by("-residual_score")
    )


@login_required
def critical_high(request):
    return render(request, "reports/critical_high.html", {"risks": _critical_high_qs()})


def critical_high_csv(request):
    rows = [[r.risk_id, r.title, r.category.name, str(r.owner), r.residual_score, r.residual_rating, r.status, r.next_review_date or ""] for r in _critical_high_qs()]
    return _csv(rows, ["Risk ID", "Title", "Category", "Owner", "Residual score", "Rating", "Status", "Next review"], "critical-high-risks")


def critical_high_xlsx(request):
    from apps.risks.exports import xlsx_response as _x

    return _x(_critical_high_qs(), "critical-high-risks")


@login_required
def overdue_actions(request):
    actions = (
        RemediationAction.objects.filter(due_date__lt=timezone.localdate())
        .exclude(status="Completed")
        .select_related("risk", "owner")
        .order_by("due_date")
    )
    return render(request, "reports/overdue_actions.html", {"actions": actions})


def overdue_actions_csv(request):
    actions = (
        RemediationAction.objects.filter(due_date__lt=timezone.localdate())
        .exclude(status="Completed")
        .select_related("risk", "owner")
        .order_by("due_date")
    )
    rows = [[a.action_id, a.risk.risk_id, a.risk.title, a.description[:120], str(a.owner), a.priority, a.status, a.due_date, a.progress] for a in actions]
    return _csv(rows, ["Action ID", "Risk ID", "Risk title", "Action", "Owner", "Priority", "Status", "Due date", "Progress %"], "overdue-actions")


@login_required
def inherent_residual(request):
    org = _org()
    inherent = {r["inherent_rating"]: r["n"] for r in Risk.objects.exclude(status=Risk.Status.CLOSED).values("inherent_rating").annotate(n=Count("id"))}
    residual = {r["residual_rating"]: r["n"] for r in Risk.objects.exclude(status=Risk.Status.CLOSED).values("residual_rating").annotate(n=Count("id"))}
    rows = []
    for rating in RATINGS:
        i, res = inherent.get(rating, 0), residual.get(rating, 0)
        rows.append({"rating": rating, "inherent": i, "residual": res, "delta": res - i})
    improved = sum(1 for r in rows if r["delta"] < 0)
    mitigated = (
        Risk.objects.exclude(status=Risk.Status.CLOSED)
        .filter(inherent_score__gt=models.F("residual_score"))
        .select_related("category", "owner")
        .annotate(delta=models.F("inherent_score") - models.F("residual_score"))
        .order_by("-delta")[:10]
    )
    return render(request, "reports/inherent_residual.html", {
        "rows": rows,
        "improved": improved,
        "mitigated": mitigated,
        "labels": RATINGS,
        "inherent": [inherent.get(r, 0) for r in RATINGS],
        "residual": [residual.get(r, 0) for r in RATINGS],
    })


@login_required
def inherent_residual_csv(request):
    inherent = {r["inherent_rating"]: r["n"] for r in Risk.objects.exclude(status=Risk.Status.CLOSED).values("inherent_rating").annotate(n=Count("id"))}
    residual = {r["residual_rating"]: r["n"] for r in Risk.objects.exclude(status=Risk.Status.CLOSED).values("residual_rating").annotate(n=Count("id"))}
    rows = [[rating, inherent.get(rating, 0), residual.get(rating, 0), residual.get(rating, 0) - inherent.get(rating, 0)] for rating in RATINGS]
    return _csv(rows, ["Rating", "Inherent risks", "Residual risks", "Change"], "inherent-vs-residual")
