from datetime import date

from django.utils import timezone

from .models import Inquiry

# تحديد حالة الاستعلام بناءً على التطابق والصلاحية واستجابة يقين
def evaluate_verification(response):
    if not response['available']:
        return Inquiry.Status.UNAVAILABLE, 'Yaqeen service is unavailable.'

    data = response['data']

    if response['status_code'] != 200:
        return Inquiry.Status.FAILED, 'Invalid or missing record.'

    if not data.get('found') or not data.get('match'):
        return Inquiry.Status.FAILED, 'Information does not match.'

    details = data.get('data', {})
    today = timezone.localdate()

    expiry_fields = [
        'identity_expiry_date',
        'registration_expiry_date',
        'inspection_expiry_date',
        'expiry_date'
    ]

    remaining_days = []

    for field in expiry_fields:
        if field in details:
            expiry_date = date.fromisoformat(details[field])
            remaining_days.append((expiry_date - today).days)

    if any(days < 0 for days in remaining_days):
        return Inquiry.Status.FAILED, 'One or more records have expired.'

    if any(days <= 30 for days in remaining_days):
        return Inquiry.Status.REVIEW, 'One or more records expire within 30 days.'

    return Inquiry.Status.VERIFIED, 'Verification completed successfully.'


# تحويل أسماء الحقول إلى عناوين واضحة
def format_details(details):
    return {
        key.replace('_', ' ').title(): value
        for key, value in details.items()
    }