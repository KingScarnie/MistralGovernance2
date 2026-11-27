import json

from django.conf import settings
from django.db import models
from django.utils import timezone


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class AuditedModel(TimeStampedModel):
    """Adds created by / modified by tracking, populated by views."""

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+",
    )
    modified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+",
    )

    class Meta:
        abstract = True


class OrganisationSettings(models.Model):
    """Singleton holding organisation-wide, administrator-configurable values.

    Nothing organisation specific is hardcoded: name, risk ID prefix and the
    5x5 scoring thresholds all live here and can be changed at runtime.
    """

    org_name = models.CharField(max_length=200, default="IT Governance")
    org_unit = models.CharField(max_length=200, default="IT Department")
    risk_id_prefix = models.CharField(max_length=10, default="IT")
    threshold_low_max = models.PositiveSmallIntegerField(default=4, help_text="Scores up to this value are Low")
    threshold_medium_max = models.PositiveSmallIntegerField(default=9, help_text="Scores up to this value are Medium")
    threshold_high_max = models.PositiveSmallIntegerField(default=14, help_text="Scores up to this value are High. Above is Critical.")

    class Meta:
        verbose_name = "Organisation settings"
        verbose_name_plural = "Organisation settings"

    def __str__(self):
        return f"Settings — {self.org_name}"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def rating(self, score):
        """Map a 1-25 risk score to a rating using the configured thresholds."""
        if score is None:
            return ""
        if score <= self.threshold_low_max:
            return "Low"
        if score <= self.threshold_medium_max:
            return "Medium"
        if score <= self.threshold_high_max:
            return "High"
        return "Critical"


class RiskCategory(models.Model):
    name = models.CharField(max_length=120, unique=True)
    description = models.TextField(blank=True)
    colour = models.CharField(max_length=9, default="#2563eb", help_text="Hex colour used in charts")
    display_order = models.PositiveSmallIntegerField(default=100)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["display_order", "name"]
        verbose_name_plural = "Risk categories"

    def __str__(self):
        return self.name


class RiskSubcategory(models.Model):
    category = models.ForeignKey(RiskCategory, on_delete=models.CASCADE, related_name="subcategories")
    name = models.CharField(max_length=120)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        unique_together = [("category", "name")]

    def __str__(self):
        return f"{self.category.name} — {self.name}"


class AuditLog(models.Model):
    class Actions(models.TextChoices):
        CREATE = "create", "Created"
        UPDATE = "update", "Updated"
        DELETE = "delete", "Deleted"

    timestamp = models.DateTimeField(default=timezone.now, db_index=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    model_name = models.CharField(max_length=80)
    object_id = models.CharField(max_length=80)
    object_repr = models.CharField(max_length=255)
    action = models.CharField(max_length=10, choices=Actions.choices)
    changes = models.TextField(blank=True, help_text="JSON diff of changed fields")

    class Meta:
        ordering = ["-timestamp"]

    def __str__(self):
        return f"{self.get_action_display()} {self.model_name} {self.object_repr}"


def record_audit(instance, user, action, changes=None):
    AuditLog.objects.create(
        user=user if getattr(user, "is_authenticated", False) else None,
        model_name=instance.__class__.__name__,
        object_id=str(instance.pk),
        object_repr=str(instance)[:255],
        action=action,
        changes=json.dumps(changes or {}, default=str),
    )


def model_diff(old, new, fields):
    """Return {field: (old, new)} for fields whose value changed."""
    diff = {}
    for field in fields:
        before = getattr(old, field, None)
        after = getattr(new, field, None)
        if before != after:
            diff[field] = [str(before) if before is not None else "", str(after) if after is not None else ""]
    return diff
