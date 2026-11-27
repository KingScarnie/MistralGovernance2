from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("apps.dashboard.urls")),
    path("accounts/", include("apps.accounts.urls")),
    path("risks/", include("apps.risks.urls")),
    path("categories/", include("apps.core.urls")),
    path("controls/", include("apps.controls.urls")),
    path("actions/", include("apps.actions.urls")),
    path("assets/", include("apps.assets.urls")),
    path("reports/", include("apps.reports.urls")),
    path("settings/", include("apps.core.urls_settings")),
]
