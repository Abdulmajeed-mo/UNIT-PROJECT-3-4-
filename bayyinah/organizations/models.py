from django.db import models
from django.contrib.auth.models import User


class Organization(models.Model):

    class OrganizationType(models.TextChoices):
        CAR_DEALER = "car_dealer", "Car Dealer"
        CAR_RENTAL = "car_rental", "Car Rental"
        INSURANCE = "insurance", "Insurance"
        OTHER = "other", "Other"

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
        ORGANIZATION_REGISTERED = "organization_registered", "Registered the organization"
        ORGANIZATION_UPDATED = "organization_updated", "Updated organization settings"
        EMPLOYEE_ADDED = "employee_added", "Added an employee"
        EMPLOYEE_DEACTIVATED = "employee_deactivated", "Deactivated an employee"
        EMPLOYEE_ACTIVATED = "employee_activated", "Activated an employee"
        INQUIRY_DRAFTED = "inquiry_drafted", "Saved a draft inquiry"
        INQUIRY_UPDATED = "inquiry_updated", "Updated a draft inquiry"
        INQUIRY_DELETED = "inquiry_deleted", "Deleted a draft inquiry"
        INQUIRY_VERIFIED = "inquiry_verified", "Ran a verification"

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="audit_logs")
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="audit_logs")
    action = models.CharField(max_length=40, choices=Action.choices)
    reference = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_action_display()} - {self.created_at:%Y-%m-%d %H:%M}"
