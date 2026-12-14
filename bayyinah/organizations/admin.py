from django.contrib import admin
from .models import Organization, Membership, AuditLog


class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "organization_type", "email", "is_active", "created_at")
    list_editable = ("is_active",)
    list_filter = ("organization_type", "is_active")
    search_fields = ("name", "email")


class MembershipAdmin(admin.ModelAdmin):
    list_display = ("user", "organization", "created_at")
    list_filter = ("organization",)
    search_fields = ("user__username", "organization__name")


class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("action", "user", "organization", "reference", "created_at")
    list_filter = ("action", "organization")
    search_fields = ("reference", "user__username")


admin.site.register(Organization, OrganizationAdmin)
admin.site.register(Membership, MembershipAdmin)
admin.site.register(AuditLog, AuditLogAdmin)
