from django.urls import path
from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.dashboard_view, name="dashboard_view"),
    path("history/", views.history_view, name="history_view"),
]
