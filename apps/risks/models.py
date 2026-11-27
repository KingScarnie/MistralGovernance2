from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from apps.core.models import AuditedModel, OrganisationSettings

class Risk(AuditedModel):
    class Treatment(models.TextChoices):
        ACCEPT = "Accept", "Accept"
        MITIGATE = "Mitigate", "Mitigate"
        TRANSFER = "Transfer", "Transfer"
        AVOID = "Avoid", "Avoid"

    class Status(models.TextChoices):
        OPEN = "Open", "Open"
        IN_PROGRESS = "In Progress", "In Progress"
        MONITORING = "Monitoring", "Monitoring"
        ACCEPTED = "Accepted", "Accepted"
        CLOSED = "Closed", "Closed"

    class ReviewFrequency(models.TextChoices):
        MONTHLY = "Monthly", "Monthly"
        QUARTERLY = "Quarterly", "Quarterly"
        SEMI_ANNUAL = "Semi-annual", "Semi-annual"
        ANNUAL = "Annual", "Annual"

    # --- Identification
    risk_id = models.CharField(max_length=20, unique=True, editable=False)
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.ForeignKey("core.RiskCategory", on_delete=models.PROTECT, related_name="risks")
    subcategory = models.ForeignKey(
        "core.RiskSubcategory", null=True, blank=True, on_delete=models.SET_NULL, related_name="risks",
    )
    date_identified = models.DateField(default=timezone.localdate)
    identified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="identified_risks",
    )

    # --- Assessment
    likelihood = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    impact = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    inherent_score = models.PositiveSmallIntegerField(default=1, editable=False)
    inherent_rating = models.CharField(max_length=10, default="Low", editable=False)
    existing_controls = models.TextField(blank=True)
    residual_likelihood = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="Leave blank to mirror the inherent assessment",
    )
    residual_impact = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    residual_score = models.PositiveSmallIntegerField(default=1, editable=False)
    residual_rating = models.CharField(max_length=10, default="Low", editable=False)

    # --- Management
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="owned_risks",
    )
    action_owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="action_owned_risks",
    )
    treatment = models.CharField(max_length=10, choices=Treatment.choices, default=Treatment.MITIGATE)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.OPEN)
    target_resolution_date = models.DateField(null=True, blank=True)
    next_review_date = models.DateField(null=True, blank=True)
    review_frequency = models.CharField(
        max_length=12, choices=ReviewFrequency.choices, default=ReviewFrequency.QUARTERLY,
    )
    business_impact = models.TextField(blank=True)
    regulatory_relevance = models.BooleanField(default=False)
    comments = models.TextField(blank=True)

    # --- Links
    controls = models.ManyToManyField("controls.Control", blank=True, related_name="risks")
    assets = models.ManyToManyField("assets.Asset", blank=True, related_name="risks")

    class Meta:
        ordering = ["risk_id"]

    def __str__(self):
        return f"{self.risk_id} — {self.title}"

    def save(self, *args, recalculate=False, **kwargs):
        if not self.risk_id:
            self.risk_id = self.generate_id()
        self._update_scores(recalculate=recalculate)
        super().save(*args, **kwargs)

    def generate_id(self):
        org = OrganisationSettings.load()
        prefix = (org.risk_id_prefix or "IT").upper()
        last = (
            Risk.objects.filter(risk_id__regex=rf"^{prefix}-\d+$")
            .order_by("-risk_id")
            .values_list("risk_id", flat=True)
            .first()
        )
        number = int(last.split("-")[1]) + 1 if last else 1
        return f"{prefix}-{number:03d}"

    def _update_scores(self, recalculate=False):
        """Compute scores/ratings from the configured thresholds.

        A blank residual assessment mirrors the inherent assessment, and the
        effective values are persisted so filters, heatmap clicks and exports
        stay consistent.
        """
        org = OrganisationSettings.load()
        self.inherent_score = self.likelihood * self.impact
        self.inherent_rating = org.rating(self.inherent_score)
        if self.residual_likelihood is None:
            self.residual_likelihood = self.likelihood
        if self.residual_impact is None:
            self.residual_impact = self.impact
        self.residual_score = self.residual_likelihood * self.residual_impact
        self.residual_rating = org.rating(self.residual_score)

    # ------------------------------------------------------------- properties
    @property
    def effective_residual(self):
        return (self.residual_likelihood or self.likelihood, self.residual_impact or self.impact)

    @property
    def is_open(self):
        return self.status not in (self.Status.CLOSED, self.Status.ACCEPTED)

    @property
    def under_treatment(self):
        return self.is_open and self.treatment == self.Treatment.MITIGATE

    @property
    def overdue_actions_count(self):
        return self.actions.filter(due_date__lt=timezone.localdate()).exclude(status="Completed").count()

    @property
    def open_actions_count(self):
        return self.actions.exclude(status="Completed").count()

    @property
    def needs_review(self):
        return self.is_open and self.next_review_date and self.next_review_date <= timezone.localdate()
