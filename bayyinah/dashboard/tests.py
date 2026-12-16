from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from inquiries.models import Inquiry
from organizations.models import AuditLog, Organization

PASSWORD = "Strong-pass-2026"


class PlatformDashboardTests(TestCase):

    def setUp(self):
        call_command("setup_roles", stdout=StringIO())
        self.client.post(reverse("accounts:sign_up_view"), {
            "organization_name": "Al Noor Motors",
            "organization_type": "car_dealer",
            "organization_email": "info@noor.test",
            "organization_region": "eastern",
            "organization_city": "dammam",
            "first_name": "Sara",
            "last_name": "Ahmed",
            "username": "sara",
            "email": "sara@noor.test",
            "password": PASSWORD,
            "confirm_password": PASSWORD,
        })
        self.organization = Organization.objects.get(name="Al Noor Motors")
        self.manager = User.objects.get(username="sara")
        self.admin = User.objects.create_superuser("admin", "admin@site.test", PASSWORD)
        self.second = Organization.objects.create(name="Riyadh Rent", organization_type="car_rental", email="ops@rent.test", region="riyadh", city="riyadh")

    def test_admin_lands_on_platform_dashboard(self):
        self.client.force_login(self.admin)
        self.assertRedirects(self.client.get(reverse("dashboard:dashboard_view")), reverse("dashboard:platform_view"))

    def test_platform_lists_every_organization(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("dashboard:platform_view"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.context["organizations"]), {self.organization, self.second})
        self.assertEqual(response.context["totals"]["organizations"], 2)
        self.assertContains(response, "Dammam")

    def test_platform_search(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("dashboard:platform_view"), {"search": "rent"})
        self.assertEqual(list(response.context["organizations"]), [self.second])

    def test_organization_logs(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("dashboard:organization_logs_view", args=[self.organization.id]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].paginator.count, 1)
        self.assertEqual(response.context["page_obj"][0].action, AuditLog.Action.ORGANIZATION_REGISTERED)
        self.assertContains(response, "Eastern Province")

    def test_unknown_organization_logs(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("dashboard:organization_logs_view", args=[9999])).status_code, 404)

    def test_only_admin_can_open_platform(self):
        self.assertRedirects(self.client.get(reverse("dashboard:platform_view")), f"{reverse('accounts:sign_in_view')}?next={reverse('dashboard:platform_view')}")
        self.client.force_login(self.manager)
        self.assertEqual(self.client.get(reverse("dashboard:platform_view")).status_code, 403)
        self.assertEqual(self.client.get(reverse("dashboard:organization_logs_view", args=[self.organization.id])).status_code, 403)

    def test_manager_dashboard(self):
        self.client.force_login(self.manager)
        response = self.client.get(reverse("dashboard:dashboard_view"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["counts"]["total"], 0)

    def test_report_page_highlights_history(self):
        inquiry = Inquiry.objects.create(
            reference_number="BYN-TEST00000001",
            organization=self.organization,
            created_by=self.manager,
            inquiry_type=Inquiry.InquiryType.IDENTITY,
            national_id="1000000001",
            date_of_birth="1998-05-15",
        )
        self.client.force_login(self.manager)
        report = self.client.get(reverse("inquiries:inquiry_detail_view", args=[inquiry.pk]))
        self.assertContains(report, f'class="nav-link active" href="{reverse("dashboard:history_view")}"')
        new = self.client.get(reverse("inquiries:new_inquiry_view"))
        self.assertContains(new, f'class="nav-link active" href="{reverse("inquiries:new_inquiry_view")}"')
