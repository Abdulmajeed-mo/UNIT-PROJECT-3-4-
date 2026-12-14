from django.contrib import admin
from .models import Inquiry, VerificationResult


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = (
        'reference_number',
        'organization',
        'created_by',
        'inquiry_type',
        'status',
        'created_at'
    )

    search_fields = (
        'reference_number',
        'organization__name',
        'created_by__username'
    )

    list_filter = ('inquiry_type', 'status', 'created_at')
    ordering = ('-created_at',)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(VerificationResult)
class VerificationResultAdmin(admin.ModelAdmin):
    list_display = (
        'inquiry',
        'identity_match',
        'ownership_match',
        'document_valid',
        'verified_at'
    )

    search_fields = ('inquiry__reference_number',)
    ordering = ('-verified_at',)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False