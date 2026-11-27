from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.category_list, name="category_list"),
    path("new/", views.category_create, name="category_create"),
    path("<int:pk>/edit/", views.category_edit, name="category_edit"),
    path("<int:pk>/toggle/", views.category_toggle, name="category_toggle"),
    path("subcategories/new/", views.subcategory_create, name="subcategory_create"),
    path("subcategories/<int:pk>/delete/", views.subcategory_delete, name="subcategory_delete"),
]
