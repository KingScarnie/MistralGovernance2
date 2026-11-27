from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.decorators import admin_required

from .forms import OrganisationSettingsForm, RiskCategoryForm, RiskSubcategoryForm
from .models import AuditLog, OrganisationSettings, RiskCategory, RiskSubcategory, record_audit

User = get_user_model()


# ---------------------------------------------------------------- categories
@admin_required
@login_required
def category_list(request):
    categories = RiskCategory.objects.annotate(
        risk_count=Count("risks", distinct=True),
        sub_count=Count("subcategories", distinct=True),
    ).prefetch_related("subcategories")
    sub_form = RiskSubcategoryForm()
    return render(request, "core/category_list.html", {"categories": categories, "sub_form": sub_form})


@admin_required
@login_required
def category_create(request):
    form = RiskCategoryForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        record_audit(obj, request.user, "create")
        messages.success(request, f"Category “{obj.name}” created.")
        return redirect("core:category_list")
    return render(request, "core/category_form.html", {"form": form, "title": "New risk category"})


@admin_required
@login_required
def category_edit(request, pk):
    obj = get_object_or_404(RiskCategory, pk=pk)
    form = RiskCategoryForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        old = RiskCategory.objects.get(pk=obj.pk)
        obj = form.save()
        from .models import model_diff

        record_audit(obj, request.user, "update", model_diff(old, obj, ["name", "description", "colour", "display_order", "is_active"]))
        messages.success(request, f"Category “{obj.name}” updated.")
        return redirect("core:category_list")
    return render(request, "core/category_form.html", {"form": form, "title": f"Edit — {obj.name}", "object": obj})


@admin_required
@require_POST
def category_toggle(request, pk):
    obj = get_object_or_404(RiskCategory, pk=pk)
    obj.is_active = not obj.is_active
    obj.save(update_fields=["is_active", "updated_at"])
    record_audit(obj, request.user, "update", {"is_active": [not obj.is_active, obj.is_active]})
    messages.success(request, f"Category “{obj.name}” {'activated' if obj.is_active else 'deactivated'}.")
    return redirect("core:category_list")


@admin_required
@require_POST
def subcategory_create(request):
    form = RiskSubcategoryForm(request.POST)
    if form.is_valid():
        obj = form.save()
        record_audit(obj, request.user, "create")
        messages.success(request, f"Subcategory “{obj.name}” added.")
    else:
        messages.error(request, "Could not add subcategory — check the values.")
    return redirect("core:category_list")


@admin_required
@require_POST
def subcategory_delete(request, pk):
    obj = get_object_or_404(RiskSubcategory, pk=pk)
    if obj.risks.exists():
        messages.error(request, "Subcategory is in use by risks and cannot be deleted.")
    else:
        record_audit(obj, request.user, "delete")
        obj.delete()
        messages.success(request, "Subcategory deleted.")
    return redirect("core:category_list")


# ------------------------------------------------------------------ settings
@admin_required
def settings_view(request):
    org = OrganisationSettings.load()
    form = OrganisationSettingsForm(request.POST or None, instance=org)
    if request.method == "POST" and form.is_valid():
        old = OrganisationSettings.load()
        obj = form.save()
        from .models import model_diff

        record_audit(obj, request.user, "update", model_diff(old, obj, ["org_name", "org_unit", "risk_id_prefix", "threshold_low_max", "threshold_medium_max", "threshold_high_max"]))
        messages.success(request, "Organisation settings saved. Existing risk ratings have been recalculated.")
        from apps.risks.models import Risk

        for risk in Risk.objects.all():
            risk.save(recalculate=True)
        return redirect("settings:settings")
    return render(request, "core/settings.html", {"form": form})


@admin_required
def user_list(request):
    users = User.objects.all()
    return render(request, "core/user_list.html", {"users": users})


@admin_required
def user_create(request):
    errors = None
    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        email = (request.POST.get("email") or "").strip()
        first_name = (request.POST.get("first_name") or "").strip()
        last_name = (request.POST.get("last_name") or "").strip()
        role = request.POST.get("role", "standard")
        password = request.POST.get("password") or ""
        try:
            if not username:
                raise ValidationError("Username is required.")
            validate_password(password)
            user = User.objects.create_user(
                username=username, email=email, password=password,
                first_name=first_name, last_name=last_name, role=role,
            )
            record_audit(user, request.user, "create", {"role": ["", role]})
            messages.success(request, f"User “{username}” created.")
            return redirect("core:user_list")
        except ValidationError as exc:
            errors = exc.messages
    return render(request, "core/user_form.html", {"errors": errors})


@admin_required
@require_POST
def user_toggle(request, pk):
    user = get_object_or_404(User, pk=pk)
    if user == request.user:
        messages.error(request, "You cannot deactivate your own account.")
    else:
        user.is_active = not user.is_active
        user.save(update_fields=["is_active"])
        messages.success(request, f"User “{user.get_username()}” {'enabled' if user.is_active else 'disabled'}.")
    return redirect("core:user_list")


@admin_required
@require_POST
def user_role(request, pk):
    user = get_object_or_404(User, pk=pk)
    role = request.POST.get("role")
    if role in ("administrator", "standard"):
        user.role = role
        user.save(update_fields=["role"])
        record_audit(user, request.user, "update", {"role": [role, role]})
        messages.success(request, f"Role updated for “{user.get_username()}”.")
    return redirect("core:user_list")


# ---------------------------------------------------------------- audit trail
@admin_required
def audit_log(request):
    entries = AuditLog.objects.all()
    model_name = request.GET.get("model", "")
    action = request.GET.get("action", "")
    if model_name:
        entries = entries.filter(model_name=model_name)
    if action:
        entries = entries.filter(action=action)
    model_names = AuditLog.objects.values_list("model_name", flat=True).distinct().order_by("model_name")
    return render(request, "core/audit_log.html", {
        "entries": entries[:300],
        "model_names": model_names,
        "selected_model": model_name,
        "selected_action": action,
    })
