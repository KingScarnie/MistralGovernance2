from django.contrib.auth import get_user_model
from django.db import models
from django.utils import timezone

from apps.core.models import AuditedModel

User = get_user_model()


class RemediationAction(AuditedModel):
    class Priority(models.TextChoices):
        CRITICAL = "Critical", "Critical"
        HIGH = "High", "High"
        MEDIUM = "Medium", "Medium"
        LOW = "Low", "Low"

    class Status(models.TextChoices):
        NOT_STARTED = "Not Started", "Not Started"
        IN_PROGRESS = "In Progress", "In Progress"
        ON_HOLD = "On Hold", "On Hold"
        COMPLETED = "Completed", "Completed"

    action_id = models.CharField(max_length=20, unique=True, editable=False)
    risk = models.ForeignKey("risks.Risk", on_delete=models.CASCADE, related_name="actions")
    description = models.TextField()
    owner = models.ForeignKey(User, on_delete=models.PROTECT, related_name="remediation_actions")
    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.MEDIUM)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.NOT_STARTED)
    start_date = models.DateField(null=True, blank=True)
    due_date = models.DateField(null=True, blank=True)
    completion_date = models.DateField(null=True, blank=True)
    progress = models.PositiveSmallIntegerField(default=0)
    comments = models.TextField(blank=True)

    class Meta:
        ordering = ["due_date", "action_id"]

    def __str__(self):
        return f"{self.action_id} — {self.risk.risk_id}"

    def save(self, *args, **kwargs):
        if not self.action_id:
            last = RemediationAction.objects.order_by("-action_id").values_list("action_id", flat=True).first()
            number = int(last.split("-")[1]) + 1 if last and last.startswith("ACT-") else 1
            self.action_id = f"ACT-{number:03d}"
        if self.status == self.Status.COMPLETED and self.progress < 100:
            self.progress = 100
        if not self.completion_date and self.status == self.Status.COMPLETED:
            self.completion_date = timezone.localdate()
        super().save(*args, **kwargs)

    @property
    def is_overdue(self):
        return bool(
            self.due_date
            and self.status != self.Status.COMPLETED
            and self.due_date < timezone.localdate()
        )
