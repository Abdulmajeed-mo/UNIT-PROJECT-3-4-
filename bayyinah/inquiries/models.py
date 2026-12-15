from django.db import models
from django.contrib.auth.models import User
from organizations.models import Organization
from main.translate import text_lazy

# مودل الاستعلامات
class Inquiry(models.Model):

    class InquiryType(models.TextChoices):
        IDENTITY = 'identity', text_lazy("identity")
        VEHICLE = 'vehicle', text_lazy("vehicle")
        DOCUMENT = 'document', text_lazy("document")

    class Status(models.TextChoices):
        DRAFT = 'draft', text_lazy("draft")
        VERIFIED = 'verified', text_lazy("verified")
        REVIEW = 'review', text_lazy("needs_review_title")
        FAILED = 'failed', text_lazy("failed")
        UNAVAILABLE = 'unavailable', text_lazy("unavailable")

    reference_number = models.CharField(max_length=20, unique=True)

    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name='inquiries'
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='inquiries'
    )

    inquiry_type = models.CharField(
        max_length=20,
        choices=InquiryType.choices
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT
    )

    national_id = models.CharField(max_length=10)
    date_of_birth = models.DateField()

    sequence_number = models.CharField(max_length=20, blank=True)
    plate_number = models.CharField(max_length=4, blank=True)
    plate_letters = models.CharField(max_length=3, blank=True)

    document_number = models.CharField(max_length=30, blank=True)
    document_type = models.CharField(max_length=100, blank=True)

    previous_inquiry = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reverifications'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def masked_national_id(self):
        return '*' * 6 + self.national_id[-4:]

    def __str__(self):
        return self.reference_number


# هذا المودل مسؤول عن تخزين نتيجة التحقق القادمة من يقين لكل استعلام
class VerificationResult(models.Model):
    inquiry = models.OneToOneField(
        Inquiry,
        on_delete=models.CASCADE,
        related_name='result'
    )

    identity_match = models.BooleanField(default=False)
    ownership_match = models.BooleanField(null=True, blank=True)
    document_valid = models.BooleanField(null=True, blank=True)

    details = models.JSONField(default=dict, blank=True)
    message = models.TextField(blank=True)
    verified_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.inquiry.reference_number