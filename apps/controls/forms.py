from django import forms
from django.contrib.auth import get_user_model

from .models import Control

User = get_user_model()


class ControlForm(forms.ModelForm):
    class Meta:
        model = Control
        fields = [
            "name", "description", "category", "owner", "implementation_status",
            "effectiveness", "evidence_reference", "last_reviewed", "next_review",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "category": forms.Select(attrs={"class": "form-select"}),
            "owner": forms.Select(attrs={"class": "form-select"}),
            "implementation_status": forms.Select(attrs={"class": "form-select"}),
            "effectiveness": forms.Select(attrs={"class": "form-select"}),
            "evidence_reference": forms.TextInput(attrs={"class": "form-control"}),
            "last_reviewed": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "next_review": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["owner"].queryset = User.objects.filter(is_active=True)
