from django.urls import path
from . import views

app_name = "organizations"

urlpatterns = [
    path("employees/", views.employees_view, name="employees_view"),
    path("employees/add/", views.add_employee_view, name="add_employee_view"),
    path("employees/<int:membership_id>/toggle/", views.toggle_employee_view, name="toggle_employee_view"),
    path("settings/", views.settings_view, name="settings_view"),
    path("activity/", views.activity_view, name="activity_view"),
]
