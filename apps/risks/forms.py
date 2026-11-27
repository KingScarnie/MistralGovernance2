from django import forms
from django.contrib.auth import get_user_model

from apps.core.models import RiskSubcategory

from .models import Risk

User = get_user_model()

DATE_ATTRS = {"type": "date", "class": "form-control"}


class RiskForm(forms.ModelForm):
    class Meta:
        model = Risk
        fields = [
            "title", "description", "category", "subcategory", "date_identified", "identified_by",
            "likelihood", "impact", "existing_controls", "residual_likelihood", "residual_impact",
            "owner", "action_owner", "treatment", "status", "target_resolution_date",
            "next_review_date", "review_frequency", "business_impact", "regulatory_relevance",
            "comments", "controls", "assets",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "category": forms.Select(attrs={"class": "form-select", "id": "id_category"}),
            "subcategory": forms.Select(attrs={"class": "form-select", "id": "id_subcategory"}),
            "date_identified": forms.DateInput(attrs=DATE_ATTRS),
            "identified_by": forms.Select(attrs={"class": "form-select"}),
            "likelihood": forms.Select(attrs={"class": "form-select"}, choices=[(i, f"{i} — {lbl}") for i, lbl in [(1, "Rare"), (2, "Unlikely"), (3, "Possible"), (4, "Likely"), (5, "Almost certain")]]),
            "impact": forms.Select(attrs={"class": "form-select"}, choices=[(i, f"{i} — {lbl}") for i, lbl in [(1, "Insignificant"), (2, "Minor"), (3, "Moderate"), (4, "Major"), (5, "Severe")]]),
            "existing_controls": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "residual_likelihood": forms.Select(attrs={"class": "form-select"}, choices=[("", "Same as inherent")] + [(i, f"{i} — {lbl}") for i, lbl in [(1, "Rare"), (2, "Unlikely"), (3, "Possible"), (4, "Likely"), (5, "Almost certain")]]),
            "residual_impact": forms.Select(attrs={"class": "form-select"}, choices=[("", "Same as inherent")] + [(i, f"{i} — {lbl}") for i, lbl in [(1, "Insignificant"), (2, "Minor"), (3, "Moderate"), (4, "Major"), (5, "Severe")]]),
            "owner": forms.Select(attrs={"class": "form-select"}),
            "action_owner": forms.Select(attrs={"class": "form-select"}),
            "treatment": forms.Select(attrs={"class": "form-select"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "target_resolution_date": forms.DateInput(attrs=DATE_ATTRS),
            "next_review_date": forms.DateInput(attrs=DATE_ATTRS),
            "review_frequency": forms.Select(attrs={"class": "form-select"}),
            "business_impact": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "regulatory_relevance": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "comments": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "controls": forms.SelectMultiple(attrs={"class": "form-select", "size": 6}),
            "assets": forms.SelectMultiple(attrs={"class": "form-select", "size": 6}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        users = User.objects.filter(is_active=True).order_by("first_name", "last_name", "username")
        for name in ("owner", "action_owner", "identified_by"):
            self.fields[name].queryset = users
        self.fields["subcategory"].queryset = RiskSubcategory.objects.select_related("category").filter(is_active=True)
        self.fields["subcategory"].required = False
        self.fields["subcategory"].empty_label = "— None —"
        for name in ("action_owner", "identified_by"):
            self.fields[name].required = False
            self.fields[name].empty_label = "— None —"
        for name in ("controls", "assets"):
            self.fields[name].required = False
        if self.instance and self.instance.pk:
            self.fields["residual_likelihood"].initial = self.instance.residual_likelihood
            self.fields["residual_impact"].initial = self.instance.residual_impact

    def clean(self):
        cleaned = super().clean()
        cleaned["residual_likelihood"] = cleaned.get("residual_likelihood") or None
        cleaned["residual_impact"] = cleaned.get("residual_impact") or None
        return cleaned
