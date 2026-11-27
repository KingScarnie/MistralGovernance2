from django.urls import path

from . import views

app_name = "reports"

urlpatterns = [
    path("", views.index, name="index"),
    path("executive-summary/", views.exec_summary, name="exec_summary"),
    path("executive-summary.pdf", views.exec_summary_pdf, name="exec_summary_pdf"),
    path("heatmap/", views.heatmap_report, name="heatmap_report"),
    path("by-category/", views.by_category, name="by_category"),
    path("by-category.csv", views.by_category_csv, name="by_category_csv"),
    path("critical-high/", views.critical_high, name="critical_high"),
    path("critical-high.csv", views.critical_high_csv, name="critical_high_csv"),
    path("critical-high.xlsx", views.critical_high_xlsx, name="critical_high_xlsx"),
    path("overdue-actions/", views.overdue_actions, name="overdue_actions"),
    path("overdue-actions.csv", views.overdue_actions_csv, name="overdue_actions_csv"),
    path("inherent-residual/", views.inherent_residual, name="inherent_residual"),
    path("inherent-residual.csv", views.inherent_residual_csv, name="inherent_residual_csv"),
]
