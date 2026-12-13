from django.contrib import admin
from .models import Citizen, Vehicle, Document


@admin.register(Citizen)
class CitizenAdmin(admin.ModelAdmin):
    list_display = ('national_id', 'full_name', 'nationality', 'identity_expiry_date')
    search_fields = ('national_id', 'full_name')
    list_filter = ('nationality',)


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ('sequence_number', 'plate_number', 'plate_letters', 'make', 'model', 'owner')
    search_fields = ('sequence_number', 'plate_number', 'owner__national_id')
    list_filter = ('make', 'model_year')


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('document_number', 'document_type', 'holder', 'expiry_date')
    search_fields = ('document_number', 'holder__national_id')
    list_filter = ('document_type',)