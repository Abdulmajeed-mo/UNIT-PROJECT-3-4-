from django.urls import path
from . import views

app_name = "main"

urlpatterns = [
    path("", views.home_view, name="home_view"),
    path("team/", views.team_view, name="team_view"),
    path("theme/", views.toggle_theme_view, name="toggle_theme_view"),
    path("language/", views.toggle_language_view, name="toggle_language_view"),
]
