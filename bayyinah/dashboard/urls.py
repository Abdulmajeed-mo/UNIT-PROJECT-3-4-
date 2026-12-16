from django.urls import path
from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.dashboard_view, name="dashboard_view"),
    path("history/", views.history_view, name="history_view"),
    path("platform/", views.platform_view, name="platform_view"),
    path("platform/<int:organization_id>/", views.organization_logs_view, name="organization_logs_view"),
]
