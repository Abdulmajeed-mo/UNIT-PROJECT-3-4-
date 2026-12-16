from django.db import transaction
from django.utils import timezone
from .models import Membership, AuditLog, OrganizationChangeRequest


def get_user_organization(user):
    if not user.is_authenticated:
        return None
    try:
        return user.membership.organization
    except Membership.DoesNotExist:
        return None


def log_action(user, action, reference=""):
    organization = get_user_organization(user)
    if organization:
        AuditLog.objects.create(organization=organization, user=user, action=action, reference=reference)


def review_change_request(change_request, reviewer, approve):
    organization = change_request.organization
    with transaction.atomic():
        if approve:
            organization.name = change_request.name
            organization.organization_type = change_request.organization_type
            organization.email = change_request.email
            organization.region = change_request.region
            organization.city = change_request.city
            organization.save()
            change_request.status = OrganizationChangeRequest.Status.APPROVED
            action = AuditLog.Action.ORGANIZATION_CHANGE_APPROVED
        else:
            change_request.status = OrganizationChangeRequest.Status.REJECTED
            action = AuditLog.Action.ORGANIZATION_CHANGE_REJECTED
        change_request.reviewed_at = timezone.now()
        change_request.save()
        AuditLog.objects.create(organization=organization, user=reviewer, action=action)
