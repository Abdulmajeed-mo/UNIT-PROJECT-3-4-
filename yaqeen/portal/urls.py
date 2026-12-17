from django.urls import path

from . import views


app_name = 'portal'

urlpatterns = [
    path('', views.dashboard_view, name='dashboard_view'),
    path('login/', views.login_view, name='login_view'),
    path('logout/', views.logout_view, name='logout_view'),
    path('logs/', views.logs_view, name='logs_view'),
    path('records/', views.records_view, name='records_view'),
    path('theme/', views.toggle_theme_view, name='toggle_theme_view'),
]