from django.contrib.auth import get_user_model
from django.db import models
from django.utils import timezone

from apps.core.models import AuditedModel

User = get_user_model()


class Control(AuditedModel):
    class ImplementationStatus(models.TextChoices):
        NOT_IMPLEMENTED = "Not Implemented", "Not Implemented"
        IN_DESIGN = "In Design", "In Design"
        PARTIAL = "Partially Implemented", "Partially Implemented"
        IMPLEMENTED = "Implemented", "Implemented"

    class Effectiveness(models.TextChoices):
        NONE = "None", "None"
        LOW = "Low", "Low"
        MODERATE = "Moderate", "Moderate"
        HIGH = "High", "High"

    class ControlCategory(models.TextChoices):
        PREVENTIVE = "Preventive", "Preventive"
        DETECTIVE = "Detective", "Detective"
        CORRECTIVE = "Corrective", "Corrective"
        DIRECTIVE = "Directive", "Directive"
        TECHNICAL = "Technical", "Technical"
        OPERATIONAL = "Operational", "Operational"

    control_id = models.CharField(max_length=20, unique=True, editable=False)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=15, choices=ControlCategory.choices, default=ControlCategory.TECHNICAL)
    owner = models.ForeignKey(User, on_delete=models.PROTECT, related_name="owned_controls")
    implementation_status = models.CharField(
        max_length=25, choices=ImplementationStatus.choices, default=ImplementationStatus.NOT_IMPLEMENTED,
    )
    effectiveness = models.CharField(max_length=10, choices=Effectiveness.choices, default=Effectiveness.MODERATE)
    evidence_reference = models.CharField(max_length=255, blank=True)
    last_reviewed = models.DateField(null=True, blank=True)
    next_review = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["control_id"]

    def __str__(self):
        return f"{self.control_id} — {self.name}"

    def save(self, *args, **kwargs):
        if not self.control_id:
            last = Control.objects.order_by("-control_id").values_list("control_id", flat=True).first()
            number = int(last.split("-")[1]) + 1 if last and last.startswith("CTL-") else 1
            self.control_id = f"CTL-{number:03d}"
        super().save(*args, **kwargs)

    @property
    def review_overdue(self):
        return bool(self.next_review and self.next_review < timezone.localdate())
