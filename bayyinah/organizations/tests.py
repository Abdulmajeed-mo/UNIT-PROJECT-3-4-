from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import AuditLog, Membership, Organization, OrganizationChangeRequest

PASSWORD = "Strong-pass-2026"


class OrganizationTests(TestCase):

    def setUp(self):
        call_command("setup_roles", stdout=StringIO())
        self.client.post(reverse("accounts:sign_up_view"), {
            "organization_name": "Al Noor Motors",
            "organization_type": "car_dealer",
            "organization_email": "info@noor.test",
            "organization_region": "riyadh",
            "organization_city": "riyadh",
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
        self.client.force_login(self.manager)

    def add_employee(self, username="khalid"):
        return self.client.post(reverse("organizations:add_employee_view"), {
            "first_name": "Khalid",
            "last_name": "Saleh",
            "username": username,
            "email": f"{username}@noor.test",
            "password": "Temp-pass-2026",
        })

    def request_changes(self, **changes):
        data = {"name": "Al Noor Motors", "organization_type": "car_dealer", "email": "info@noor.test", "region": "riyadh", "city": "riyadh"}
        data.update(changes)
        return self.client.post(reverse("organizations:settings_view"), data)

    def test_manager_adds_employee(self):
        response = self.add_employee()
        self.assertRedirects(response, reverse("organizations:employees_view"))
        employee = User.objects.get(username="khalid")
        self.assertEqual(employee.membership.organization, self.organization)
        self.assertFalse(employee.membership.is_manager())
        self.assertTrue(AuditLog.objects.filter(organization=self.organization, action=AuditLog.Action.EMPLOYEE_ADDED).exists())

    def test_employees_page_shows_each_person(self):
        self.add_employee()
        response = self.client.get(reverse("organizations:employees_view"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "@khalid")
        self.assertContains(response, "@sara")

    def test_employee_cannot_open_settings(self):
        self.add_employee()
        self.client.force_login(User.objects.get(username="khalid"))
        self.assertEqual(self.client.get(reverse("organizations:settings_view")).status_code, 403)

    def test_region_change_waits_for_approval(self):
        response = self.request_changes(region="eastern", city="dammam")
        self.assertRedirects(response, reverse("organizations:settings_view"))
        change_request = OrganizationChangeRequest.objects.get(organization=self.organization)
        self.assertEqual(change_request.status, OrganizationChangeRequest.Status.PENDING)
        self.assertEqual((change_request.region, change_request.city), ("eastern", "dammam"))
        self.organization.refresh_from_db()
        self.assertEqual((self.organization.region, self.organization.city), ("riyadh", "riyadh"))

    def test_settings_require_region_and_city(self):
        response = self.request_changes(region="", city="")
        self.assertEqual(response.status_code, 200)
        self.assertIn("region", response.context["form"].errors)
        self.assertIn("city", response.context["form"].errors)
        self.assertFalse(OrganizationChangeRequest.objects.exists())

    def test_no_request_when_nothing_changed(self):
        self.request_changes()
        self.assertFalse(OrganizationChangeRequest.objects.exists())

    def test_admin_approves_change(self):
        self.request_changes(name="Al Noor Cars", region="makkah", city="jeddah")
        change_request = OrganizationChangeRequest.objects.get()
        self.client.force_login(self.admin)
        page = self.client.get(reverse("organizations:change_requests_view"))
        self.assertContains(page, "Jeddah")
        self.client.post(reverse("organizations:review_change_request_view", args=[change_request.id]), {"decision": "approve"})
        self.organization.refresh_from_db()
        self.assertEqual((self.organization.name, self.organization.region, self.organization.city), ("Al Noor Cars", "makkah", "jeddah"))
        self.assertTrue(AuditLog.objects.filter(action=AuditLog.Action.ORGANIZATION_CHANGE_APPROVED).exists())

    def test_admin_rejects_change(self):
        self.request_changes(city="taif")
        change_request = OrganizationChangeRequest.objects.get()
        self.client.force_login(self.admin)
        self.client.post(reverse("organizations:review_change_request_view", args=[change_request.id]), {"decision": "reject"})
        self.organization.refresh_from_db()
        change_request.refresh_from_db()
        self.assertEqual(self.organization.city, "riyadh")
        self.assertEqual(change_request.status, OrganizationChangeRequest.Status.REJECTED)

    def test_manager_cannot_review_requests(self):
        self.assertEqual(self.client.get(reverse("organizations:change_requests_view")).status_code, 403)

    def test_activity_log_shows_and_filters(self):
        self.add_employee()
        response = self.client.get(reverse("organizations:activity_view"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].paginator.count, 2)
        response = self.client.get(reverse("organizations:activity_view"), {"action": AuditLog.Action.EMPLOYEE_ADDED})
        self.assertEqual(response.context["page_obj"].paginator.count, 1)

    def test_delete_employee(self):
        self.add_employee()
        membership = Membership.objects.get(user__username="khalid")
        self.client.post(reverse("organizations:delete_employee_view", args=[membership.id]))
        self.assertFalse(User.objects.filter(username="khalid").exists())
