from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from apps.accounts.decorators import admin_required
from apps.core.models import model_diff, record_audit

from .exports import csv_response, xlsx_response
from .forms import RiskForm
from .models import Risk

User = get_user_model()

SORT_MAP = {
    "risk_id": "risk_id",
    "title": "title",
    "category": "category__name",
    "inherent": "inherent_score",
    "residual": "residual_score",
    "status": "status",
    "review": "next_review_date",
    "updated": "-updated_at",
}


def filtered_risks(request):
    """Apply the shared register filters; used by list view and all exports/reports."""
    qs = Risk.objects.select_related("category", "subcategory", "owner").prefetch_related("assets")
    params = request.GET
    q = params.get("q", "").strip()
    if q:
        qs = qs.filter(Q(risk_id__icontains=q) | Q(title__icontains=q) | Q(description__icontains=q))
    if params.get("category"):
        qs = qs.filter(category_id=params["category"])
    if params.get("subcategory"):
        qs = qs.filter(subcategory_id=params["subcategory"])
    if params.get("rating"):
        qs = qs.filter(residual_rating=params["rating"])
    if params.get("inherent_rating"):
        qs = qs.filter(inherent_rating=params["inherent_rating"])
    if params.get("status"):
        qs = qs.filter(status=params["status"])
    if params.get("treatment"):
        qs = qs.filter(treatment=params["treatment"])
    if params.get("owner"):
        qs = qs.filter(owner_id=params["owner"])
    if params.get("likelihood"):
        qs = qs.filter(likelihood=params["likelihood"])
    if params.get("impact"):
        qs = qs.filter(impact=params["impact"])
    if params.get("residual_likelihood"):
        qs = qs.filter(residual_likelihood=params["residual_likelihood"])
    if params.get("residual_impact"):
        qs = qs.filter(residual_impact=params["residual_impact"])
    if params.get("regulatory") == "1":
        qs = qs.filter(regulatory_relevance=True)
    return qs


@login_required
def risk_list(request):
    qs = filtered_risks(request)
    sort = request.GET.get("sort", "risk_id")
    direction = "-" if request.GET.get("dir") == "desc" else ""
    order = SORT_MAP.get(sort, "risk_id")
    qs = qs.order_by(direction + order.lstrip("-"), "risk_id")
    page_size = 15
    page = Paginator(qs, page_size).get_page(request.GET.get("page"))

    template = "risks/partials/risk_table.html" if request.headers.get("HX-Request") else "risks/risk_list.html"
    context = {
        "page_obj": page,
        "risks": page.object_list,
        "sort": sort,
        "dir": request.GET.get("dir", "asc"),
        "owners": User.objects.filter(is_active=True),
        "total_count": qs.count(),
    }
    response = render(request, template, context)
    if request.headers.get("HX-Request"):
        response["HX-Push-Url"] = reverse("risks:list") + "?" + request.GET.urlencode()
    return response


@login_required
def risk_detail(request, pk):
    risk = get_object_or_404(Risk.objects.select_related("category", "subcategory", "owner", "action_owner", "identified_by"), pk=pk)
    from apps.core.models import AuditLog

    history = AuditLog.objects.filter(model_name="Risk", object_id=str(risk.pk))[:20]
    return render(
        request,
        "risks/risk_detail.html",
        {"risk": risk, "history": history, "status_choices": Risk.Status.choices},
    )


@login_required
def risk_create(request):
    initial = {}
    if request.method == "POST":
        form = RiskForm(request.POST)
        if form.is_valid():
            risk = form.save(commit=False)
            risk.identified_by = request.user
            risk.modified_by = request.user
            risk.created_by = request.user
            risk.save()
            form.save_m2m()
            record_audit(risk, request.user, "create")
            messages.success(request, f"Risk {risk.risk_id} created.")
            return redirect("risks:detail", pk=risk.pk)
    else:
        form = RiskForm(initial=initial)
    return render(request, "risks/risk_form.html", {"form": form, "title": "Create risk"})


@login_required
def risk_edit(request, pk):
    risk = get_object_or_404(Risk, pk=pk)
    if request.method == "POST":
        old = Risk.objects.get(pk=risk.pk)
        old_controls = set(old.controls.values_list("pk", flat=True))
        old_assets = set(old.assets.values_list("pk", flat=True))
        form = RiskForm(request.POST, instance=risk)
        if form.is_valid():
            risk = form.save(commit=False)
            risk.modified_by = request.user
            risk.save(recalculate=True)
            form.save_m2m()
            changes = model_diff(old, risk, [
                "title", "description", "category", "subcategory", "likelihood", "impact",
                "inherent_score", "inherent_rating", "residual_likelihood", "residual_impact",
                "residual_score", "residual_rating", "existing_controls", "owner", "action_owner",
                "treatment", "status", "target_resolution_date", "next_review_date",
                "review_frequency", "business_impact", "regulatory_relevance", "comments",
            ])
            new_controls = set(risk.controls.values_list("pk", flat=True))
            new_assets = set(risk.assets.values_list("pk", flat=True))
            if old_controls != new_controls:
                changes["controls"] = [len(old_controls), len(new_controls)]
            if old_assets != new_assets:
                changes["assets"] = [len(old_assets), len(new_assets)]
            record_audit(risk, request.user, "update", changes)
            messages.success(request, f"Risk {risk.risk_id} updated.")
            return redirect("risks:detail", pk=risk.pk)
    else:
        form = RiskForm(instance=risk)
    return render(request, "risks/risk_form.html", {"form": form, "title": f"Edit — {risk.risk_id}", "object": risk})


@admin_required
def risk_delete(request, pk):
    risk = get_object_or_404(Risk, pk=pk)
    if request.method == "POST":
        record_audit(risk, request.user, "delete")
        risk_id = risk.risk_id
        risk.delete()
        messages.success(request, f"Risk {risk_id} deleted.")
        return redirect("risks:list")
    return render(request, "risks/risk_delete.html", {"risk": risk})


@admin_required
@require_POST
def risk_status(request, pk):
    risk = get_object_or_404(Risk, pk=pk)
    new_status = request.POST.get("status")
    valid = [choice[0] for choice in Risk.Status.choices]
    if new_status in valid:
        old = Risk.objects.get(pk=risk.pk)
        risk.status = new_status
        risk.modified_by = request.user
        risk.save(recalculate=True)
        record_audit(risk, request.user, "update", model_diff(old, risk, ["status"]))
        messages.success(request, f"{risk.risk_id} status set to {new_status}.")
    return redirect("risks:detail", pk=risk.pk)


@login_required
def export_csv(request):
    return csv_response(filtered_risks(request))


@login_required
def export_xlsx(request):
    return xlsx_response(filtered_risks(request))
