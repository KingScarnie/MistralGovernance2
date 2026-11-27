from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.decorators import admin_required
from apps.core.models import record_audit

from .forms import AssetForm
from .models import Asset


@login_required
def asset_list(request):
    qs = Asset.objects.annotate(risk_count=Count("risks", distinct=True))
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(description__icontains=q) | Q(supplier__icontains=q))
    if request.GET.get("type"):
        qs = qs.filter(asset_type=request.GET["type"])
    if request.GET.get("criticality"):
        qs = qs.filter(criticality=request.GET["criticality"])
    page = Paginator(qs, 12).get_page(request.GET.get("page"))
    return render(request, "assets/asset_list.html", {
        "page_obj": page,
        "assets": page.object_list,
        "total_count": qs.count(),
        "types": Asset.AssetType.choices,
        "criticalities": Asset.Criticality.choices,
    })


@login_required
def asset_create(request):
    form = AssetForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        asset = form.save(commit=False)
        asset.created_by = request.user
        asset.modified_by = request.user
        asset.save()
        record_audit(asset, request.user, "create")
        messages.success(request, f"Asset “{asset.name}” created.")
        return redirect("assets:list")
    return render(request, "assets/asset_form.html", {"form": form, "title": "Register asset / service"})


@login_required
def asset_edit(request, pk):
    asset = get_object_or_404(Asset, pk=pk)
    form = AssetForm(request.POST or None, instance=asset)
    if request.method == "POST" and form.is_valid():
        asset = form.save(commit=False)
        asset.modified_by = request.user
        asset.save()
        record_audit(asset, request.user, "update")
        messages.success(request, f"Asset “{asset.name}” updated.")
        return redirect("assets:list")
    return render(request, "assets/asset_form.html", {"form": form, "title": f"Edit — {asset.name}", "object": asset})


@admin_required
@require_POST
def asset_delete(request, pk):
    asset = get_object_or_404(Asset, pk=pk)
    if asset.risks.exists():
        messages.error(request, "Asset is linked to risks and cannot be deleted. Remove the links first.")
        return redirect("assets:list")
    record_audit(asset, request.user, "delete")
    asset.delete()
    messages.success(request, "Asset deleted.")
    return redirect("assets:list")
