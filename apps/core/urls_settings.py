from django.urls import path

from . import views

app_name = "settings"

urlpatterns = [
    path("", views.settings_view, name="settings"),
    path("users/", views.user_list, name="user_list"),
    path("users/new/", views.user_create, name="user_create"),
    path("users/<int:pk>/toggle/", views.user_toggle, name="user_toggle"),
    path("users/<int:pk>/role/", views.user_role, name="user_role"),
    path("audit-log/", views.audit_log, name="audit_log"),
]
