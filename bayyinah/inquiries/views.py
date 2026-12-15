from uuid import uuid4

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.db import transaction

from organizations.models import AuditLog
from organizations.utils import get_user_organization, log_action

from .forms import InquiryForm

from .services import verify_identity, verify_vehicle, verify_document

from .models import Inquiry, VerificationResult

from .utils import evaluate_verification, format_details, result_message
from django.views.decorators.http import require_POST

from django.contrib import messages
from main.translate import text

from django.utils import timezone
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
        
    return {'available': False}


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
                messages.success(request, text("draft_saved_successfully"))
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
            messages.info(request, text("verification_request_processed"))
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



# عرض تفاصيل الاستعلام ونتيجته حسب صلاحيات المستخدم
@login_required
def inquiry_detail_view(request, inquiry_id):
    organization = get_user_organization(request.user)

    if (
        organization is None
        or not organization.is_active
        or not request.user.has_perm('inquiries.view_inquiry')
    ):
        return render(request, '403.html', status=403)

    inquiries = Inquiry.objects.filter(
        organization=organization
    ).select_related('created_by', 'result')

    if not request.user.membership.is_manager():
        inquiries = inquiries.filter(created_by=request.user)

    try:
        inquiry = inquiries.get(pk=inquiry_id)

    except Inquiry.DoesNotExist:
        return render(request, '404.html', status=404)

    result = getattr(inquiry, 'result', None)

    return render(request, 'inquiries/inquiry_detail.html', {
        'inquiry': inquiry,
        'formatted_details': format_details(result.details) if result else {},
        'result_message': result_message(result.message) if result else ''
    })
    



# معالجة نتيجة التحقق وحفظها وتحديث حالة الاستعلام
def save_verification_result(inquiry, response):
    status, message = evaluate_verification(
        response,
        inquiry.inquiry_type
    )

    data = response.get('data', {})

    if not isinstance(data, dict):
        data = {}

    matched = data.get('match') is True
    details = data.get('data', {})
    available = status != Inquiry.Status.UNAVAILABLE

    inquiry.status = status
    inquiry.save(update_fields=['status', 'updated_at'])

    VerificationResult.objects.update_or_create(
        inquiry=inquiry,
        defaults={
            'identity_match': (
                available
                and matched
                and inquiry.inquiry_type in (
                    Inquiry.InquiryType.IDENTITY,
                    Inquiry.InquiryType.VEHICLE
                )
            ),
            'ownership_match': (
                matched
                if available
                and inquiry.inquiry_type == Inquiry.InquiryType.VEHICLE
                else None
            ),
            'document_valid': (
                status in (
                    Inquiry.Status.VERIFIED,
                    Inquiry.Status.REVIEW
                )
                if available
                and inquiry.inquiry_type == Inquiry.InquiryType.DOCUMENT
                else None
            ),
            'details': details if available and isinstance(details, dict) else {},
            'message': message,
            'verified_at': timezone.now()
        }
    )



# تعديل الاستعلامات المسموح بتعديلها حسب حالة الاستعلام وصلاحية المستخدم
@login_required
def update_inquiry_view(request, inquiry_id):
    organization = get_user_organization(request.user)

    if (
        organization is None
        or not organization.is_active
        or not request.user.has_perm('inquiries.change_inquiry')
    ):
        return render(request, '403.html', status=403)

    try:
        inquiry = Inquiry.objects.get(
            pk=inquiry_id,
            organization=organization,
            created_by=request.user
        )

    except Inquiry.DoesNotExist:
        return render(request, '404.html', status=404)

    if inquiry.status not in (
        Inquiry.Status.DRAFT,
        Inquiry.Status.UNAVAILABLE
    ):
        return render(request, '403.html', status=403)

    if request.method == 'POST':
        form = InquiryForm(request.POST, instance=inquiry)

        if form.is_valid():
            with transaction.atomic():
                inquiry = form.save(commit=False)
                inquiry.status = Inquiry.Status.DRAFT
                inquiry.save()

                VerificationResult.objects.filter(
                    inquiry=inquiry
                ).delete()

                log_action(
                    request.user,
                    AuditLog.Action.INQUIRY_UPDATED,
                    inquiry.reference_number
                )
            messages.success(request, text("inquiry_updated_successfully"))
            return redirect(
                'inquiries:inquiry_detail_view',
                inquiry_id=inquiry.pk
            )

    else:
        form = InquiryForm(instance=inquiry)

    return render(request, 'inquiries/update_inquiry.html', {
        'form': form,
        'inquiry': inquiry
    })



# حذف الاستعلامات غير المكتملة وتسجيل عملية الحذف
@login_required
@require_POST
def delete_inquiry_view(request, inquiry_id):
    organization = get_user_organization(request.user)

    if (
        organization is None
        or not organization.is_active
        or not request.user.has_perm('inquiries.delete_inquiry')
    ):
        return render(request, '403.html', status=403)

    try:
        inquiry = Inquiry.objects.get(
            pk=inquiry_id,
            organization=organization,
            created_by=request.user
        )

    except Inquiry.DoesNotExist:
        return render(request, '404.html', status=404)

    if inquiry.status not in (
        Inquiry.Status.DRAFT,
        Inquiry.Status.UNAVAILABLE
    ):
        return render(request, '403.html', status=403)

    with transaction.atomic():
        reference_number = inquiry.reference_number
        inquiry.delete()

        log_action(
            request.user,
            AuditLog.Action.INQUIRY_DELETED,
            reference_number
        )
    messages.success(request, text("inquiry_deleted_successfully"))
    return redirect('inquiries:new_inquiry_view')





# إعادة محاولة التحقق من الاستعلام عند تعذر الاتصال بيقين
@login_required
@require_POST
def retry_inquiry_view(request, inquiry_id):
    organization = get_user_organization(request.user)

    if (
        organization is None
        or not organization.is_active
        or not request.user.has_perm('inquiries.change_inquiry')
    ):
        return render(request, '403.html', status=403)

    try:
        inquiry = Inquiry.objects.get(
            pk=inquiry_id,
            organization=organization,
            created_by=request.user
        )

    except Inquiry.DoesNotExist:
        return render(request, '404.html', status=404)

    if inquiry.status not in (
        Inquiry.Status.DRAFT,
        Inquiry.Status.UNAVAILABLE
    ):
        return render(request, '403.html', status=403)

    response = perform_verification(inquiry)

    with transaction.atomic():
        save_verification_result(inquiry, response)

        log_action(
            request.user,
            AuditLog.Action.INQUIRY_VERIFIED,
            inquiry.reference_number
        )
    messages.info(request, text("verification_request_processed_again"))
    return redirect(
        'inquiries:inquiry_detail_view',
        inquiry_id=inquiry.pk
    )



# إعادة التحقق بإنشاء استعلام جديد مرتبط بالاستعلام السابق
@login_required
@require_POST
def reverify_inquiry_view(request, inquiry_id):
    organization = get_user_organization(request.user)

    if (
        organization is None
        or not organization.is_active
        or not request.user.has_perm('inquiries.view_inquiry')
        or not request.user.has_perm('inquiries.add_inquiry')
    ):
        return render(request, '403.html', status=403)

    inquiries = Inquiry.objects.filter(organization=organization)

    if not request.user.membership.is_manager():
        inquiries = inquiries.filter(created_by=request.user)

    try:
        previous = inquiries.get(pk=inquiry_id)

    except Inquiry.DoesNotExist:
        return render(request, '404.html', status=404)

    if previous.status not in (
        Inquiry.Status.VERIFIED,
        Inquiry.Status.REVIEW,
        Inquiry.Status.FAILED
    ):
        return render(request, '403.html', status=403)

    inquiry = Inquiry(
        reference_number=generate_reference_number(),
        organization=organization,
        created_by=request.user,
        inquiry_type=previous.inquiry_type,
        national_id=previous.national_id,
        date_of_birth=previous.date_of_birth,
        sequence_number=previous.sequence_number,
        plate_number=previous.plate_number,
        plate_letters=previous.plate_letters,
        document_number=previous.document_number,
        document_type=previous.document_type,
        previous_inquiry=previous
    )

    response = perform_verification(inquiry)

    with transaction.atomic():
        inquiry.save()
        save_verification_result(inquiry, response)

        log_action(
            request.user,
            AuditLog.Action.INQUIRY_VERIFIED,
            inquiry.reference_number
        )
    messages.info(request, text("verification_request_processed_again"))
    return redirect(
        'inquiries:inquiry_detail_view',
        inquiry_id=inquiry.pk
    )