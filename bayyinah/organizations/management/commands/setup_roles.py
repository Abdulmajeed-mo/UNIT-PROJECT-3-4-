from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission


MANAGER_PERMISSIONS = [
    "view_organization",
    "change_organization",
    "view_membership",
    "add_membership",
    "change_membership",
    "delete_membership",
    "view_auditlog",
    "view_inquiry",
    "add_inquiry",
    "change_inquiry",
    "delete_inquiry",
]

EMPLOYEE_PERMISSIONS = [
    "view_inquiry",
    "add_inquiry",
    "change_inquiry",
    "delete_inquiry",
]


class Command(BaseCommand):
    help = "Create the Managers and Employees groups with their permissions."

    def handle(self, *args, **options):
        managers, created = Group.objects.get_or_create(name="Managers")
        managers.permissions.set(Permission.objects.filter(codename__in=MANAGER_PERMISSIONS))

        employees, created = Group.objects.get_or_create(name="Employees")
        employees.permissions.set(Permission.objects.filter(codename__in=EMPLOYEE_PERMISSIONS))

        self.stdout.write(f"Managers: {managers.permissions.count()} permissions")
        self.stdout.write(f"Employees: {employees.permissions.count()} permissions")
