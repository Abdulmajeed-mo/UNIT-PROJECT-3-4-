from .models import Membership, AuditLog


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
