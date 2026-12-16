from django.contrib import admin
from .models import Organization, Membership, AuditLog, OrganizationChangeRequest
from .utils import review_change_request


class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "organization_type", "region", "city", "email", "is_active", "created_at")
    list_editable = ("is_active",)
    list_filter = ("organization_type", "region", "is_active")
    search_fields = ("name", "email")


class MembershipAdmin(admin.ModelAdmin):
    list_display = ("user", "organization", "created_at")
    list_filter = ("organization",)
    search_fields = ("user__username", "organization__name")


class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("action", "user", "organization", "reference", "created_at")
    list_filter = ("action", "organization")
    search_fields = ("reference", "user__username")


class OrganizationChangeRequestAdmin(admin.ModelAdmin):
    list_display = ("organization", "name", "organization_type", "region", "city", "email", "status", "requested_by", "created_at")
    list_filter = ("status",)
    search_fields = ("organization__name", "name", "email")
    actions = ["approve_requests", "reject_requests"]

    @admin.action(description="Approve selected requests")
    def approve_requests(self, request, queryset):
        for change_request in queryset.filter(status=OrganizationChangeRequest.Status.PENDING):
            review_change_request(change_request, request.user, True)

    @admin.action(description="Reject selected requests")
    def reject_requests(self, request, queryset):
        for change_request in queryset.filter(status=OrganizationChangeRequest.Status.PENDING):
            review_change_request(change_request, request.user, False)


admin.site.register(Organization, OrganizationAdmin)
admin.site.register(Membership, MembershipAdmin)
admin.site.register(AuditLog, AuditLogAdmin)
admin.site.register(OrganizationChangeRequest, OrganizationChangeRequestAdmin)
