from .models import OrganizationChangeRequest


def platform(request):
    user = getattr(request, "user", None)
    if user is None or not user.is_superuser:
        return {}
    return {"pending_change_requests": OrganizationChangeRequest.objects.filter(status=OrganizationChangeRequest.Status.PENDING).count()}
