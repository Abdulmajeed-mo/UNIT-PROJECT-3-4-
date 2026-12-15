from django.db import models
from django.contrib.auth.models import User
from main.translate import text_lazy


class Organization(models.Model):

    class OrganizationType(models.TextChoices):
        CAR_DEALER = "car_dealer", text_lazy("car_dealer")
        CAR_RENTAL = "car_rental", text_lazy("car_rental")
        INSURANCE = "insurance", text_lazy("insurance")
        OTHER = "other", text_lazy("other")

    name = models.CharField(max_length=150)
    organization_type = models.CharField(max_length=20, choices=OrganizationType.choices)
    email = models.EmailField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Membership(models.Model):

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="membership")
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="memberships")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.organization.name}"

    def is_manager(self):
        return self.user.groups.filter(name="Managers").exists()


class AuditLog(models.Model):

    class Action(models.TextChoices):
        ORGANIZATION_REGISTERED = "organization_registered", text_lazy("registered_organization")
        ORGANIZATION_UPDATED = "organization_updated", text_lazy("updated_organization_settings")
        EMPLOYEE_ADDED = "employee_added", text_lazy("added_employee")
        EMPLOYEE_DEACTIVATED = "employee_deactivated", text_lazy("deactivated_employee")
        EMPLOYEE_ACTIVATED = "employee_activated", text_lazy("activated_employee")
        EMPLOYEE_DELETED = "employee_deleted", text_lazy("deleted_employee")
        INQUIRY_DRAFTED = "inquiry_drafted", text_lazy("saved_draft_inquiry")
        INQUIRY_UPDATED = "inquiry_updated", text_lazy("updated_draft_inquiry")
        INQUIRY_DELETED = "inquiry_deleted", text_lazy("deleted_draft_inquiry")
        INQUIRY_VERIFIED = "inquiry_verified", text_lazy("ran_verification")
        ORGANIZATION_CHANGE_REQUESTED = "organization_change_requested", text_lazy("requested_org_changes")
        ORGANIZATION_CHANGE_APPROVED = "organization_change_approved", text_lazy("approved_org_changes")
        ORGANIZATION_CHANGE_REJECTED = "organization_change_rejected", text_lazy("rejected_org_changes")

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="audit_logs")
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="audit_logs")
    action = models.CharField(max_length=40, choices=Action.choices)
    reference = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_action_display()} - {self.created_at:%Y-%m-%d %H:%M}"


class OrganizationChangeRequest(models.Model):

    class Status(models.TextChoices):
        PENDING = "pending", text_lazy("pending")
        APPROVED = "approved", text_lazy("approved")
        REJECTED = "rejected", text_lazy("rejected")

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="change_requests")
    requested_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="change_requests")
    name = models.CharField(max_length=150)
    organization_type = models.CharField(max_length=20, choices=Organization.OrganizationType.choices)
    email = models.EmailField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.organization.name} - {self.get_status_display()}"
