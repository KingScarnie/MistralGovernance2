from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.decorators import admin_required
from apps.core.models import model_diff, record_audit
from apps.risks.models import Risk

from .forms import RemediationActionForm
from .models import RemediationAction

User = get_user_model()


@login_required
def action_list(request):
    qs = RemediationAction.objects.select_related("risk", "owner")
    params = request.GET
    q = params.get("q", "").strip()
    if q:
        qs = qs.filter(Q(action_id__icontains=q) | Q(description__icontains=q) | Q(risk__risk_id__icontains=q) | Q(risk__title__icontains=q))
    if params.get("status"):
        qs = qs.filter(status=params["status"])
    if params.get("priority"):
        qs = qs.filter(priority=params["priority"])
    if params.get("owner"):
        qs = qs.filter(owner_id=params["owner"])
    if params.get("overdue") == "1":
        qs = qs.filter(due_date__lt=timezone.localdate()).exclude(status="Completed")
    page = Paginator(qs, 15).get_page(request.GET.get("page"))
    return render(request, "actions/action_list.html", {
        "page_obj": page,
        "actions": page.object_list,
        "total_count": qs.count(),
        "overdue_count": RemediationAction.objects.filter(due_date__lt=timezone.localdate()).exclude(status="Completed").count(),
        "owners": User.objects.filter(is_active=True),
        "statuses": RemediationAction.Status.choices,
        "priorities": RemediationAction.Priority.choices,
    })


@login_required
def action_create(request):
    risk = None
    risk_pk = request.GET.get("risk") or request.POST.get("risk")
    if risk_pk:
        risk = Risk.objects.filter(pk=risk_pk).first()
    form = RemediationActionForm(request.POST or None, risk=risk)
    if request.method == "POST" and form.is_valid():
        action = form.save(commit=False)
        action.created_by = request.user
        action.modified_by = request.user
        action.save()
        record_audit(action, request.user, "create")
        messages.success(request, f"Action {action.action_id} created.")
        return redirect("actions:list")
    return render(request, "actions/action_form.html", {"form": form, "title": "Create remediation action"})


@login_required
def action_edit(request, pk):
    action = get_object_or_404(RemediationAction, pk=pk)
    form = RemediationActionForm(request.POST or None, instance=action)
    if request.method == "POST" and form.is_valid():
        old = RemediationAction.objects.get(pk=action.pk)
        action = form.save(commit=False)
        action.modified_by = request.user
        action.save()
        record_audit(action, request.user, "update", model_diff(old, action, [
            "risk", "description", "owner", "priority", "status", "start_date",
            "due_date", "completion_date", "progress", "comments",
        ]))
        messages.success(request, f"Action {action.action_id} updated.")
        return redirect("actions:list")
    return render(request, "actions/action_form.html", {"form": form, "title": f"Edit — {action.action_id}", "object": action})


@admin_required
@require_POST
def action_delete(request, pk):
    action = get_object_or_404(RemediationAction, pk=pk)
    record_audit(action, request.user, "delete")
    action.delete()
    messages.success(request, "Action deleted.")
    return redirect("actions:list")
