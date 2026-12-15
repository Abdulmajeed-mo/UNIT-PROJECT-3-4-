from datetime import date

from django.utils import timezone

from .models import Inquiry
from main.translate import text, text_lazy

# تحديد حالة الاستعلام بناءً على التطابق والصلاحية واستجابة يقين
def evaluate_verification(response, inquiry_type):
    unavailable = (
        Inquiry.Status.UNAVAILABLE,
        'Yaqeen service is unavailable.'
    )

    if not response.get('available'):
        return unavailable

    data = response.get('data')

    if not isinstance(data, dict):
        return unavailable

    if response.get('status_code') != 200:
        return Inquiry.Status.FAILED, 'Invalid or missing record.'

    if data.get('found') is False or data.get('match') is False:
        return Inquiry.Status.FAILED, 'Information does not match.'

    if data.get('found') is not True or data.get('match') is not True:
        return unavailable

    details = data.get('data')

    if not isinstance(details, dict):
        return unavailable

    required_expiry_fields = {
        Inquiry.InquiryType.IDENTITY: [
            'identity_expiry_date'
        ],
        Inquiry.InquiryType.VEHICLE: [
            'identity_expiry_date',
            'registration_expiry_date',
            'inspection_expiry_date'
        ],
        Inquiry.InquiryType.DOCUMENT: [
            'expiry_date'
        ]
    }

    expiry_fields = required_expiry_fields.get(inquiry_type)

    if not expiry_fields:
        return unavailable

    if any(field not in details for field in expiry_fields):
        return unavailable

    today = timezone.localdate()
    remaining_days = []

    try:
        for field in expiry_fields:
            expiry_date = date.fromisoformat(details[field])
            remaining_days.append((expiry_date - today).days)

    except (ValueError, TypeError):
        return unavailable

    if any(days < 0 for days in remaining_days):
        return Inquiry.Status.FAILED, 'One or more records have expired.'

    if any(days <= 30 for days in remaining_days):
        return Inquiry.Status.REVIEW, 'One or more records expire within 30 days.'

    return Inquiry.Status.VERIFIED, 'Verification completed successfully.'


DETAIL_LABELS = {
    'full_name': text_lazy("full_name"),
    'nationality': text_lazy("nationality"),
    'identity_expiry_date': text_lazy("identity_expiry_date"),
    'sequence_number': text_lazy("sequence_number"),
    'plate_number': text_lazy("plate_number"),
    'plate_letters': text_lazy("plate_letters"),
    'make': text_lazy("make"),
    'model': text_lazy("model"),
    'model_year': text_lazy("model_year"),
    'color': text_lazy("color"),
    'registration_expiry_date': text_lazy("registration_expiry_date"),
    'inspection_expiry_date': text_lazy("inspection_expiry_date"),
    'document_number': text_lazy("document_number"),
    'document_type': text_lazy("document_type"),
    'issuing_authority': text_lazy("issuing_authority"),
    'issue_date': text_lazy("issue_date"),
    'expiry_date': text_lazy("expiry_date"),
}


RESULT_MESSAGES = {
    'Yaqeen service is unavailable.': 'yaqeen_service_unavailable',
    'Invalid or missing record.': 'invalid_missing_record',
    'Information does not match.': 'information_does_not_match',
    'One or more records have expired.': 'one_more_records_have',
    'One or more records expire within 30 days.': 'one_more_records_expire',
    'Verification completed successfully.': 'verification_completed_successfully',
}


def result_message(message):
    key = RESULT_MESSAGES.get(message)
    return text(key) if key else message


# تحويل أسماء الحقول إلى عناوين واضحة
def format_details(details):
    return {
        DETAIL_LABELS.get(key, key.replace('_', ' ').title()): value
        for key, value in details.items()
    }