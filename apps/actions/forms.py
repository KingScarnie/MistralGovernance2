from django import forms
from django.contrib.auth import get_user_model

from apps.risks.models import Risk

from .models import RemediationAction

User = get_user_model()


class RemediationActionForm(forms.ModelForm):
    class Meta:
        model = RemediationAction
        fields = ["risk", "description", "owner", "priority", "status", "start_date", "due_date", "completion_date", "progress", "comments"]
        widgets = {
            "risk": forms.Select(attrs={"class": "form-select"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "owner": forms.Select(attrs={"class": "form-select"}),
            "priority": forms.Select(attrs={"class": "form-select"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "start_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "due_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "completion_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "progress": forms.NumberInput(attrs={"class": "form-control", "min": 0, "max": 100}),
            "comments": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }

    def __init__(self, *args, risk=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["risk"].queryset = Risk.objects.select_related("category")
        self.fields["owner"].queryset = User.objects.filter(is_active=True)
        if risk is not None and not self.instance.pk:
            self.fields["risk"].initial = risk
