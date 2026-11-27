from django.contrib import admin

from .models import AuditLog, OrganisationSettings, RiskCategory, RiskSubcategory


@admin.register(OrganisationSettings)
class OrganisationSettingsAdmin(admin.ModelAdmin):
    list_display = ("org_name", "risk_id_prefix", "threshold_low_max", "threshold_medium_max", "threshold_high_max")

    def has_add_permission(self, request):
        return not OrganisationSettings.objects.exists()


admin.site.register(RiskCategory)
admin.site.register(RiskSubcategory)
admin.site.register(AuditLog)
