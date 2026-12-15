from django.urls import path
from . import views

app_name = "organizations"

urlpatterns = [
    path("employees/", views.employees_view, name="employees_view"),
    path("employees/add/", views.add_employee_view, name="add_employee_view"),
    path("employees/<int:membership_id>/toggle/", views.toggle_employee_view, name="toggle_employee_view"),
    path("employees/<int:membership_id>/delete/", views.delete_employee_view, name="delete_employee_view"),
    path("settings/", views.settings_view, name="settings_view"),
    path("activity/", views.activity_view, name="activity_view"),
    path("change-requests/", views.change_requests_view, name="change_requests_view"),
    path("change-requests/<int:request_id>/review/", views.review_change_request_view, name="review_change_request_view"),
]
