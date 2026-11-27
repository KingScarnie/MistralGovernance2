from django.urls import path

from . import views

app_name = "actions"

urlpatterns = [
    path("", views.action_list, name="list"),
    path("new/", views.action_create, name="create"),
    path("<int:pk>/edit/", views.action_edit, name="edit"),
    path("<int:pk>/delete/", views.action_delete, name="delete"),
]
