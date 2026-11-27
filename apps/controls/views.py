from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.decorators import admin_required
from apps.core.models import model_diff, record_audit

from .forms import ControlForm
from .models import Control


@login_required
def control_list(request):
    qs = Control.objects.select_related("owner")
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(control_id__icontains=q) | Q(name__icontains=q) | Q(description__icontains=q))
    if request.GET.get("status"):
        qs = qs.filter(implementation_status=request.GET["status"])
    if request.GET.get("category"):
        qs = qs.filter(category=request.GET["category"])
    page = Paginator(qs, 12).get_page(request.GET.get("page"))
    return render(request, "controls/control_list.html", {
        "page_obj": page,
        "controls": page.object_list,
        "total_count": qs.count(),
        "statuses": Control.ImplementationStatus.choices,
        "categories": Control.ControlCategory.choices,
    })


@login_required
def control_detail(request, pk):
    control = get_object_or_404(Control.objects.select_related("owner"), pk=pk)
    return render(request, "controls/control_detail.html", {"control": control})


@login_required
def control_create(request):
    form = ControlForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        control = form.save(commit=False)
        control.created_by = request.user
        control.modified_by = request.user
        control.save()
        record_audit(control, request.user, "create")
        messages.success(request, f"Control {control.control_id} created.")
        return redirect("controls:detail", pk=control.pk)
    return render(request, "controls/control_form.html", {"form": form, "title": "Create control"})


@login_required
def control_edit(request, pk):
    control = get_object_or_404(Control, pk=pk)
    form = ControlForm(request.POST or None, instance=control)
    if request.method == "POST" and form.is_valid():
        old = Control.objects.get(pk=control.pk)
        control = form.save(commit=False)
        control.modified_by = request.user
        control.save()
        record_audit(control, request.user, "update", model_diff(old, control, [
            "name", "description", "category", "owner", "implementation_status",
            "effectiveness", "evidence_reference", "last_reviewed", "next_review",
        ]))
        messages.success(request, f"Control {control.control_id} updated.")
        return redirect("controls:detail", pk=control.pk)
    return render(request, "controls/control_form.html", {"form": form, "title": f"Edit — {control.control_id}", "object": control})


@admin_required
@require_POST
def control_delete(request, pk):
    control = get_object_or_404(Control, pk=pk)
    if control.risks.exists():
        messages.error(request, "Control is linked to risks and cannot be deleted. Remove the links first.")
        return redirect("controls:detail", pk=control.pk)
    record_audit(control, request.user, "delete")
    control.delete()
    messages.success(request, "Control deleted.")
    return redirect("controls:list")
