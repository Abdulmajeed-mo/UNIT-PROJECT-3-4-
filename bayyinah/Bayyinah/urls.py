from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("main.urls")),
    path("accounts/", include("accounts.urls")),
    path('inquiries/', include('inquiries.urls')),
    path("organization/", include("organizations.urls")),
    path("dashboard/", include("dashboard.urls")),
]
