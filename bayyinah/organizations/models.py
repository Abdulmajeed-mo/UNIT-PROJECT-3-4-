from django.db import models
from django.contrib.auth.models import User
from main.translate import text_lazy


class Organization(models.Model):

    class OrganizationType(models.TextChoices):
        CAR_DEALER = "car_dealer", text_lazy("car_dealer")
        CAR_RENTAL = "car_rental", text_lazy("car_rental")
        INSURANCE = "insurance", text_lazy("insurance")
        OTHER = "other", text_lazy("other")

    class Region(models.TextChoices):
        RIYADH = "riyadh", text_lazy("region_riyadh")
        MAKKAH = "makkah", text_lazy("region_makkah")
        MADINAH = "madinah", text_lazy("region_madinah")
        EASTERN = "eastern", text_lazy("region_eastern")
        QASSIM = "qassim", text_lazy("region_qassim")
        ASIR = "asir", text_lazy("region_asir")
        TABUK = "tabuk", text_lazy("region_tabuk")
        HAIL = "hail", text_lazy("region_hail")
        NORTHERN_BORDERS = "northern_borders", text_lazy("region_northern_borders")
        JAZAN = "jazan", text_lazy("region_jazan")
        NAJRAN = "najran", text_lazy("region_najran")
        AL_BAHAH = "al_bahah", text_lazy("region_al_bahah")
        AL_JAWF = "al_jawf", text_lazy("region_al_jawf")

    class City(models.TextChoices):
        RIYADH = "riyadh", text_lazy("city_riyadh")
        JEDDAH = "jeddah", text_lazy("city_jeddah")
        MAKKAH = "makkah", text_lazy("city_makkah")
        MADINAH = "madinah", text_lazy("city_madinah")
        DAMMAM = "dammam", text_lazy("city_dammam")
        KHOBAR = "khobar", text_lazy("city_khobar")
        DHAHRAN = "dhahran", text_lazy("city_dhahran")
        AL_AHSA = "al_ahsa", text_lazy("city_al_ahsa")
        JUBAIL = "jubail", text_lazy("city_jubail")
        QATIF = "qatif", text_lazy("city_qatif")
        HAFR_AL_BATIN = "hafr_al_batin", text_lazy("city_hafr_al_batin")
        BURAIDAH = "buraidah", text_lazy("city_buraidah")
        UNAIZAH = "unaizah", text_lazy("city_unaizah")
        AL_RASS = "al_rass", text_lazy("city_al_rass")
        ABHA = "abha", text_lazy("city_abha")
        KHAMIS_MUSHAIT = "khamis_mushait", text_lazy("city_khamis_mushait")
        BISHA = "bisha", text_lazy("city_bisha")
        TABUK = "tabuk", text_lazy("city_tabuk")
        HAIL = "hail", text_lazy("city_hail")
        ARAR = "arar", text_lazy("city_arar")
        JAZAN = "jazan", text_lazy("city_jazan")
        NAJRAN = "najran", text_lazy("city_najran")
        AL_BAHAH = "al_bahah", text_lazy("city_al_bahah")
        SAKAKA = "sakaka", text_lazy("city_sakaka")
        TAIF = "taif", text_lazy("city_taif")
        YANBU = "yanbu", text_lazy("city_yanbu")
        AL_KHARJ = "al_kharj", text_lazy("city_al_kharj")
        AL_MAJMAAH = "al_majmaah", text_lazy("city_al_majmaah")
        AL_ULA = "al_ula", text_lazy("city_al_ula")
        AL_QURAYYAT = "al_qurayyat", text_lazy("city_al_qurayyat")

    name = models.CharField(max_length=150)
    organization_type = models.CharField(max_length=20, choices=OrganizationType.choices)
    email = models.EmailField()
    region = models.CharField(max_length=30, choices=Region.choices, blank=True)
    city = models.CharField(max_length=30, choices=City.choices, blank=True)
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
    region = models.CharField(max_length=30, choices=Organization.Region.choices, blank=True)
    city = models.CharField(max_length=30, choices=Organization.City.choices, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.organization.name} - {self.get_status_display()}"
