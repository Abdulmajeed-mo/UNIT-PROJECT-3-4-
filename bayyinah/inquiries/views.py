from uuid import uuid4

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.db import transaction

from organizations.models import AuditLog
from organizations.utils import get_user_organization, log_action

from .forms import InquiryForm

from .services import verify_identity, verify_vehicle, verify_document

from .models import Inquiry, VerificationResult
from .utils import evaluate_verification


# نربط صفحة التحقق بالفورم وخدمة يقين

# توليد رقم مرجعي فريد لكل استعلام
def generate_reference_number():
    return f'BYN-{uuid4().hex[:12].upper()}'

## إرسال طلب التحقق إلى يقين حسب نوع الاستعلام
def perform_verification(inquiry):
    payload = {
        'national_id': inquiry.national_id,
        'date_of_birth': inquiry.date_of_birth.isoformat()
    }

    if inquiry.inquiry_type == Inquiry.InquiryType.IDENTITY:
        return verify_identity(payload)

    if inquiry.inquiry_type == Inquiry.InquiryType.VEHICLE:
        if inquiry.sequence_number:
            payload['sequence_number'] = inquiry.sequence_number
        else:
            payload['plate_number'] = inquiry.plate_number
            payload['plate_letters'] = inquiry.plate_letters

        return verify_vehicle(payload)

    if inquiry.inquiry_type == Inquiry.InquiryType.DOCUMENT:
        return verify_document({
            'document_number': inquiry.document_number,
            'document_type': inquiry.document_type,
            'holder_national_id': inquiry.national_id
        })


# إنشاء استعلام جديد والتحقق منه أو حفظه كمسودة
@login_required
def new_inquiry_view(request):
    organization = get_user_organization(request.user)

    if (
        organization is None
        or not organization.is_active
        or not request.user.has_perm('inquiries.add_inquiry')
    ):
        return render(request, '403.html', status=403)

    inquiry_type = request.GET.get('type', 'identity')

    if request.method == 'POST':
        inquiry_type = request.POST.get('inquiry_type', 'identity')

    if inquiry_type not in Inquiry.InquiryType.values:
        inquiry_type = Inquiry.InquiryType.IDENTITY

    if request.method == 'POST':
        form = InquiryForm(request.POST)
        action = request.POST.get('action')

        if form.is_valid() and action in ('draft', 'verify'):
            if action == 'draft':
                with transaction.atomic():
                    inquiry = form.save(commit=False)
                    inquiry.reference_number = generate_reference_number()
                    inquiry.organization = organization
                    inquiry.created_by = request.user
                    inquiry.status = Inquiry.Status.DRAFT
                    inquiry.save()

                    log_action(
                        request.user,
                        AuditLog.Action.INQUIRY_DRAFTED,
                        inquiry.reference_number
                    )

                return redirect(
                    'inquiries:inquiry_detail_view',
                    inquiry_id=inquiry.pk
                )

            inquiry = form.save(commit=False)
            inquiry.reference_number = generate_reference_number()
            inquiry.organization = organization
            inquiry.created_by = request.user

            response = perform_verification(inquiry)

            with transaction.atomic():
                inquiry.save()
                save_verification_result(inquiry, response)

                log_action(
                    request.user,
                    AuditLog.Action.INQUIRY_VERIFIED,
                    inquiry.reference_number
                )

            return redirect(
                'inquiries:inquiry_detail_view',
                inquiry_id=inquiry.pk
            )

    else:
        form = InquiryForm(initial={'inquiry_type': inquiry_type})

    return render(request, 'inquiries/new_inquiry.html', {
        'form': form,
        'inquiry_type': inquiry_type
    })



# عرض تفاصيل الاستعلام ونتيجة التحقق (لم تكتمل بعد)
@login_required
def inquiry_detail_view(request, inquiry_id):
    return HttpResponse('Not implemented yet', status=501)




# معالجة نتيجة التحقق وحفظها وتحديث حالة الاستعلام
def save_verification_result(inquiry, response):
    status, message = evaluate_verification(response)

    data = response.get('data', {})
    matched = data.get('match', False)
    details = data.get('data', {})

    inquiry.status = status
    inquiry.save()

    VerificationResult.objects.update_or_create(
        inquiry=inquiry,
        defaults={
            'identity_match': matched if inquiry.inquiry_type == Inquiry.InquiryType.IDENTITY else False,
            'ownership_match': matched if inquiry.inquiry_type == Inquiry.InquiryType.VEHICLE else None,
            'document_valid': (
                status in (Inquiry.Status.VERIFIED, Inquiry.Status.REVIEW)
                if inquiry.inquiry_type == Inquiry.InquiryType.DOCUMENT
                and response['available'] else None
            ),
            'details': details,
            'message': message
        }
    )