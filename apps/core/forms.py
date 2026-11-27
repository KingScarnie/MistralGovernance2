from django import forms

from .models import OrganisationSettings, RiskCategory, RiskSubcategory


class OrganisationSettingsForm(forms.ModelForm):
    class Meta:
        model = OrganisationSettings
        fields = ["org_name", "org_unit", "risk_id_prefix", "threshold_low_max", "threshold_medium_max", "threshold_high_max"]
        widgets = {
            "org_name": forms.TextInput(attrs={"class": "form-control"}),
            "org_unit": forms.TextInput(attrs={"class": "form-control"}),
            "risk_id_prefix": forms.TextInput(attrs={"class": "form-control"}),
            "threshold_low_max": forms.NumberInput(attrs={"class": "form-control", "min": 1, "max": 24}),
            "threshold_medium_max": forms.NumberInput(attrs={"class": "form-control", "min": 2, "max": 24}),
            "threshold_high_max": forms.NumberInput(attrs={"class": "form-control", "min": 3, "max": 24}),
        }

    def clean(self):
        cleaned = super().clean()
        low, medium, high = (
            cleaned.get("threshold_low_max"),
            cleaned.get("threshold_medium_max"),
            cleaned.get("threshold_high_max"),
        )
        if low is not None and medium is not None and high is not None:
            if not (low < medium < high):
                raise forms.ValidationError("Thresholds must be strictly increasing: Low < Medium < High.")
        return cleaned


class RiskCategoryForm(forms.ModelForm):
    class Meta:
        model = RiskCategory
        fields = ["name", "description", "colour", "display_order", "is_active"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
            "colour": forms.TextInput(attrs={"class": "form-control", "type": "color", "style": "height:2.4rem;width:5rem;padding:.15rem"}),
            "display_order": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
        }


class RiskSubcategoryForm(forms.ModelForm):
    class Meta:
        model = RiskSubcategory
        fields = ["category", "name", "is_active"]
        widgets = {
            "category": forms.Select(attrs={"class": "form-select"}),
            "name": forms.TextInput(attrs={"class": "form-control"}),
        }
