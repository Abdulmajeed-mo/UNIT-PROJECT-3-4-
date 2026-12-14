from django.urls import path
from . import views


app_name = 'inquiries'

urlpatterns = [
    path('new/', views.new_inquiry_view, name='new_inquiry_view'),
    path('<int:inquiry_id>/', views.inquiry_detail_view, name='inquiry_detail_view'),
    path('<int:inquiry_id>/update/', views.update_inquiry_view, name='update_inquiry_view'),
    path('<int:inquiry_id>/delete/', views.delete_inquiry_view, name='delete_inquiry_view'),
    path('<int:inquiry_id>/retry/', views.retry_inquiry_view, name='retry_inquiry_view'),
    path('<int:inquiry_id>/reverify/', views.reverify_inquiry_view, name='reverify_inquiry_view'),
]





