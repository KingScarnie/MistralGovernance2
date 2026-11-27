from django.urls import path

from . import views

app_name = "controls"

urlpatterns = [
    path("", views.control_list, name="list"),
    path("new/", views.control_create, name="create"),
    path("<int:pk>/", views.control_detail, name="detail"),
    path("<int:pk>/edit/", views.control_edit, name="edit"),
    path("<int:pk>/delete/", views.control_delete, name="delete"),
]
