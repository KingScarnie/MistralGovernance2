from django.contrib.auth import get_user_model
from django.db import models

from apps.core.models import AuditedModel

User = get_user_model()


class Asset(AuditedModel):
    """IT asset or service register entry.

    Designed to accommodate a future Microsoft Graph inventory sync: the
    external reference fields keep a stable mapping to source records.
    """

    class AssetType(models.TextChoices):
        SERVICE = "Service", "Cloud / SaaS service"
        APPLICATION = "Application", "Business application"
        INFRASTRUCTURE = "Infrastructure", "Infrastructure"
        NETWORK = "Network", "Network"
        ENDPOINT = "Endpoint", "End-user device fleet"
        DATA = "Data", "Data store"
        OTHER = "Other", "Other"

    class Criticality(models.TextChoices):
        CRITICAL = "Critical", "Critical"
        HIGH = "High", "High"
        MEDIUM = "Medium", "Medium"
        LOW = "Low", "Low"

    class LifecycleStatus(models.TextChoices):
        ACTIVE = "Active", "Active"
        PLANNED = "Planned", "Planned"
        PLANNED_REPLACEMENT = "Planned Replacement", "Planned replacement"
        END_OF_LIFE = "End of Life", "End of life"
        RETIRED = "Retired", "Retired"

    name = models.CharField(max_length=200, unique=True)
    asset_type = models.CharField(max_length=15, choices=AssetType.choices, default=AssetType.SERVICE)
    description = models.TextField(blank=True)
    business_owner = models.CharField(max_length=200, blank=True)
    technical_owner = models.CharField(max_length=200, blank=True)
    supplier = models.CharField(max_length=200, blank=True)
    criticality = models.CharField(max_length=10, choices=Criticality.choices, default=Criticality.MEDIUM)
    dependencies = models.TextField(blank=True, help_text="Other assets or services this depends on")
    lifecycle_status = models.CharField(max_length=20, choices=LifecycleStatus.choices, default=LifecycleStatus.ACTIVE)
    external_id = models.CharField(max_length=255, blank=True, help_text="External system reference (e.g. Microsoft Graph / SharePoint item ID)")

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name
