from django import forms

from .models import Asset


class AssetForm(forms.ModelForm):
    class Meta:
        model = Asset
        fields = ["name", "asset_type", "description", "business_owner", "technical_owner", "supplier", "criticality", "dependencies", "lifecycle_status"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "asset_type": forms.Select(attrs={"class": "form-select"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "business_owner": forms.TextInput(attrs={"class": "form-control"}),
            "technical_owner": forms.TextInput(attrs={"class": "form-control"}),
            "supplier": forms.TextInput(attrs={"class": "form-control"}),
            "criticality": forms.Select(attrs={"class": "form-select"}),
            "dependencies": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
            "lifecycle_status": forms.Select(attrs={"class": "form-select"}),
        }
