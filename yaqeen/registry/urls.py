from django.urls import path
from . import views


app_name = 'registry'

urlpatterns = [
    path('identity/verify/', views.verify_identity_view, name='verify_identity_view'),
    path('vehicles/lookup/', views.lookup_vehicle_view, name='lookup_vehicle_view'),
    path('documents/lookup/', views.lookup_document_view, name='lookup_document_view'),
    path('health/', views.health_view, name='health_view'),
]