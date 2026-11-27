from django.contrib import admin

from .models import Risk


@admin.register(Risk)
class RiskAdmin(admin.ModelAdmin):
    list_display = ("risk_id", "title", "category", "residual_score", "residual_rating", "status", "owner")
    list_filter = ("category", "residual_rating", "status")
    search_fields = ("risk_id", "title", "description")
