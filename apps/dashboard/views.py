from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import render
from django.utils import timezone

from apps.actions.models import RemediationAction
from apps.core.models import OrganisationSettings, RiskCategory
from apps.risks.models import Risk

RATINGS = ["Low", "Medium", "High", "Critical"]


def heatmap_grid(org):
    """5x5 matrix of residual likelihood x impact counts, from live data."""
    counts = (
        Risk.objects.exclude(status=Risk.Status.CLOSED)
        .values("residual_likelihood", "residual_impact")
        .annotate(n=Count("id"))
    )
    grid = {}
    for row in counts:
        grid[(row["residual_likelihood"], row["residual_impact"])] = row["n"]
    cells = []
    for likelihood in range(5, 0, -1):
        row = []
        for impact in range(1, 6):
            score = likelihood * impact
            row.append({
                "likelihood": likelihood,
                "impact": impact,
                "score": score,
                "rating": org.rating(score),
                "count": grid.get((likelihood, impact), 0),
            })
        cells.append(row)
    return cells


@login_required
def dashboard(request):
    org = OrganisationSettings.load()
    today = timezone.localdate()
    active = Risk.objects.exclude(status=Risk.Status.CLOSED)

    kpis = {
        "total": Risk.objects.count(),
        "critical": active.filter(residual_rating="Critical").count(),
        "high": active.filter(residual_rating="High").count(),
        "treatment": active.filter(treatment=Risk.Treatment.MITIGATE).count(),
        "overdue_actions": RemediationAction.objects.filter(due_date__lt=today).exclude(status=RemediationAction.Status.COMPLETED).count(),
        "awaiting_review": active.filter(next_review_date__lte=today).count(),
    }

    category_stats = (
        active.values("category__name", "category__colour")
        .annotate(n=Count("id"))
        .order_by("-n")
    )

    inherent_dist = {r["inherent_rating"]: r["n"] for r in active.values("inherent_rating").annotate(n=Count("id"))}
    residual_dist = {r["residual_rating"]: r["n"] for r in active.values("residual_rating").annotate(n=Count("id"))}
    comparison = {
        "labels": RATINGS,
        "inherent": [inherent_dist.get(r, 0) for r in RATINGS],
        "residual": [residual_dist.get(r, 0) for r in RATINGS],
    }

    open_actions = (
        RemediationAction.objects.exclude(status=RemediationAction.Status.COMPLETED)
        .select_related("risk", "owner")
        .order_by("due_date")[:6]
    )
    recent_risks = Risk.objects.select_related("category", "owner").order_by("-updated_at")[:6]
    upcoming = (
        active.filter(next_review_date__gte=today, next_review_date__lte=today + timedelta(days=30))
        .select_related("category", "owner")
        .order_by("next_review_date")[:6]
    )

    context = {
        "kpis": kpis,
        "heatmap": heatmap_grid(org),
        "category_stats": category_stats,
        "comparison": comparison,
        "open_actions": open_actions,
        "recent_risks": recent_risks,
        "upcoming_reviews": upcoming,
        "category_labels": [s["category__name"] for s in category_stats],
        "category_values": [s["n"] for s in category_stats],
        "category_colors": [s["category__colour"] for s in category_stats],
    }
    return render(request, "dashboard/dashboard.html", context)
