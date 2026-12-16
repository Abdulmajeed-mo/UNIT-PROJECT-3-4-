import sys
from datetime import date
from getpass import getpass

import requests
from django.conf import settings
from django.contrib.auth.models import Group, User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from inquiries.models import Inquiry
from inquiries.views import generate_reference_number, perform_verification, save_verification_result
from organizations.models import AuditLog, Membership, Organization, OrganizationChangeRequest
from organizations.utils import log_action


ORGANIZATIONS = [
    {
        "name": "Alnokhba Car Rental",
        "organization_type": Organization.OrganizationType.CAR_RENTAL,
        "email": "info@alnokhba.test",
        "region": Organization.Region.RIYADH,
        "city": Organization.City.RIYADH,
        "manager": ("faisal", "Faisal", "Alotaibi"),
        "employees": [("sara", "Sara", "Alqahtani"), ("khalid", "Khalid", "Alharbi")],
    },
    {
        "name": "Aman Insurance",
        "organization_type": Organization.OrganizationType.INSURANCE,
        "email": "info@aman.test",
        "region": Organization.Region.MAKKAH,
        "city": Organization.City.JEDDAH,
        "manager": ("noura", "Noura", "Alshehri"),
        "employees": [("omar", "Omar", "Alghamdi")],
    },
]

INQUIRIES = [
    ("sara", "verify", {"inquiry_type": Inquiry.InquiryType.IDENTITY, "national_id": "1000000001", "date_of_birth": date(1998, 5, 15)}),
    ("sara", "verify", {"inquiry_type": Inquiry.InquiryType.VEHICLE, "national_id": "1000000001", "date_of_birth": date(1998, 5, 15), "plate_number": "1234", "plate_letters": "ابد"}),
    ("khalid", "verify", {"inquiry_type": Inquiry.InquiryType.DOCUMENT, "national_id": "1000000001", "date_of_birth": date(1998, 5, 15), "document_number": "DOC-0003", "document_type": "driving_license"}),
    ("khalid", "verify", {"inquiry_type": Inquiry.InquiryType.IDENTITY, "national_id": "1000000001", "date_of_birth": date(1998, 5, 16)}),
    ("faisal", "verify", {"inquiry_type": Inquiry.InquiryType.VEHICLE, "national_id": "1000000001", "date_of_birth": date(1998, 5, 15), "sequence_number": "100000002"}),
    ("sara", "draft", {"inquiry_type": Inquiry.InquiryType.IDENTITY, "national_id": "2000000001", "date_of_birth": date(1997, 3, 10)}),
    ("omar", "verify", {"inquiry_type": Inquiry.InquiryType.DOCUMENT, "national_id": "1000000001", "date_of_birth": date(1998, 5, 15), "document_number": "DOC-0001", "document_type": "driving_license"}),
    ("omar", "verify", {"inquiry_type": Inquiry.InquiryType.IDENTITY, "national_id": "1000000002", "date_of_birth": date(1995, 8, 20)}),
    ("noura", "verify", {"inquiry_type": Inquiry.InquiryType.VEHICLE, "national_id": "2000000001", "date_of_birth": date(1997, 3, 10), "sequence_number": "100000002"}),
]

CHANGE_REQUEST = {
    "manager": "noura",
    "name": "Aman Takaful Insurance",
    "region": Organization.Region.MAKKAH,
    "city": Organization.City.JEDDAH,
}


class Command(BaseCommand):
    help = "Create two demo organizations with managers, employees, verifications and a pending change request."

    def add_arguments(self, parser):
        parser.add_argument("--password", help="One password for every demo account.")
        parser.add_argument("--reset", action="store_true", help="Delete the demo organizations and accounts first.")

    def handle(self, *args, **options):
        emails = [organization["email"] for organization in ORGANIZATIONS]
        usernames = [organization["manager"][0] for organization in ORGANIZATIONS]
        usernames += [employee[0] for organization in ORGANIZATIONS for employee in organization["employees"]]
        demo_users = User.objects.filter(username__in=usernames, email__in=self.demo_emails(usernames))

        exists = Organization.objects.filter(email__in=emails).exists() or User.objects.filter(username__in=usernames).exists()
        if exists and not options["reset"]:
            raise CommandError("Demo data already exists. Run the command again with --reset to start over.")

        password = self.get_password(options["password"])
        self.check_yaqeen()
        call_command("setup_roles", stdout=self.stdout)

        with transaction.atomic():
            if options["reset"]:
                Organization.objects.filter(email__in=emails).delete()
                demo_users.delete()
            if User.objects.filter(username__in=usernames).exists():
                raise CommandError("A demo username is already used by another account.")
            users = self.create_organizations(password)
            self.create_inquiries(users)
            self.create_change_request(users)

        self.stdout.write(self.style.SUCCESS("Demo data is ready."))
        for organization in ORGANIZATIONS:
            self.stdout.write(f"{organization['name']}: manager {organization['manager'][0]}, employees {', '.join(employee[0] for employee in organization['employees'])}")

    def demo_emails(self, usernames):
        domains = [organization["email"].split("@")[1] for organization in ORGANIZATIONS]
        return [f"{username}@{domain}" for username in usernames for domain in domains]

    def get_password(self, password):
        if not password:
            if not sys.stdin.isatty():
                raise CommandError("Pass the password with --password.")
            password = getpass("Password for the demo accounts: ")
            if password != getpass("Password again: "):
                raise CommandError("The passwords don't match.")
        try:
            validate_password(password)
        except ValidationError as error:
            raise CommandError(" ".join(error.messages))
        return password

    def check_yaqeen(self):
        url = f"{settings.YAQEEN_URL.rstrip('/')}/api/v1/health/"
        try:
            response = requests.get(url, timeout=5)
        except requests.RequestException:
            raise CommandError(f"YAQEEN is not running. Start it first: {url}")
        if response.status_code != 200:
            raise CommandError(f"YAQEEN is not running. Start it first: {url}")

    def create_user(self, organization, person, group, password):
        username, first_name, last_name = person
        user = User.objects.create_user(
            username=username,
            email=f"{username}@{organization.email.split('@')[1]}",
            password=password,
            first_name=first_name,
            last_name=last_name,
        )
        Membership.objects.create(user=user, organization=organization)
        user.groups.add(group)
        return user

    def create_organizations(self, password):
        managers = Group.objects.get(name="Managers")
        employees = Group.objects.get(name="Employees")
        users = {}

        for data in ORGANIZATIONS:
            organization = Organization.objects.create(
                name=data["name"],
                organization_type=data["organization_type"],
                email=data["email"],
                region=data["region"],
                city=data["city"],
            )
            manager = self.create_user(organization, data["manager"], managers, password)
            log_action(manager, AuditLog.Action.ORGANIZATION_REGISTERED)
            users[manager.username] = manager

            for person in data["employees"]:
                employee = self.create_user(organization, person, employees, password)
                log_action(manager, AuditLog.Action.EMPLOYEE_ADDED, employee.username[:20])
                users[employee.username] = employee

        return users

    def create_inquiries(self, users):
        for username, action, data in INQUIRIES:
            user = users[username]
            inquiry = Inquiry(
                reference_number=generate_reference_number(),
                organization=user.membership.organization,
                created_by=user,
                **data,
            )

            if action == "draft":
                inquiry.status = Inquiry.Status.DRAFT
                inquiry.save()
                log_action(user, AuditLog.Action.INQUIRY_DRAFTED, inquiry.reference_number)
                continue

            response = perform_verification(inquiry)
            inquiry.save()
            save_verification_result(inquiry, response)
            log_action(user, AuditLog.Action.INQUIRY_VERIFIED, inquiry.reference_number)

    def create_change_request(self, users):
        manager = users[CHANGE_REQUEST["manager"]]
        organization = manager.membership.organization
        OrganizationChangeRequest.objects.create(
            organization=organization,
            requested_by=manager,
            name=CHANGE_REQUEST["name"],
            organization_type=organization.organization_type,
            email=organization.email,
            region=CHANGE_REQUEST["region"],
            city=CHANGE_REQUEST["city"],
        )
        log_action(manager, AuditLog.Action.ORGANIZATION_CHANGE_REQUESTED)
