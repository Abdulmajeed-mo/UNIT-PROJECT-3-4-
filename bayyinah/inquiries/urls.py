from django.urls import path
from . import views


app_name = 'inquiries'

urlpatterns = [
    path('new/', views.new_inquiry_view, name='new_inquiry_view'),
    path('<int:inquiry_id>/', views.inquiry_detail_view, name='inquiry_detail_view'),
]