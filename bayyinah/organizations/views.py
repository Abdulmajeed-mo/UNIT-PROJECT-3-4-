from django.shortcuts import render, redirect
from django.core.paginator import Paginator
from django.http import HttpRequest
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User, Group
from django.contrib import messages
from django.db import IntegrityError, transaction
from .models import Membership, AuditLog
from .forms import EmployeeForm, OrganizationForm
from .utils import get_user_organization, log_action


@login_required
def employees_view(request: HttpRequest):
    organization = get_user_organization(request.user)
    if organization is None or not request.user.has_perm("organizations.view_membership"):
        return render(request, "403.html", status=403)

    memberships = organization.memberships.select_related("user").order_by("user__first_name")
    return render(request, "organizations/employees.html", {"organization": organization, "memberships": memberships})


@login_required
def add_employee_view(request: HttpRequest):
    organization = get_user_organization(request.user)
    if organization is None or not request.user.has_perm("organizations.add_membership"):
        return render(request, "403.html", status=403)

    if request.method == "POST":
        form = EmployeeForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            try:
                with transaction.atomic():
                    employee = User.objects.create_user(
                        username=data["username"],
                        email=data["email"],
                        password=data["password"],
                        first_name=data["first_name"],
                        last_name=data["last_name"],
                    )
                    Membership.objects.create(user=employee, organization=organization)
                    employees_group, created = Group.objects.get_or_create(name="Employees")
                    employee.groups.add(employees_group)
                    log_action(request.user, AuditLog.Action.EMPLOYEE_ADDED, employee.username[:20])

                messages.success(request, f"{employee.get_full_name()} was added. Share their username and temporary password with them.")
                return redirect("organizations:employees_view")
            except IntegrityError:
                messages.error(request, "This username is already taken. Try another one.")
            except Exception:
                messages.error(request, "The employee was not added. Try again.")
    else:
        form = EmployeeForm()

    return render(request, "organizations/add_employee.html", {"form": form})


@login_required
def toggle_employee_view(request: HttpRequest, membership_id: int):
    organization = get_user_organization(request.user)
    if organization is None or not request.user.has_perm("organizations.change_membership"):
        return render(request, "403.html", status=403)

    try:
        membership = organization.memberships.get(pk=membership_id)
    except Membership.DoesNotExist:
        return render(request, "404.html", status=404)

    if request.method == "POST":
        employee = membership.user
        if membership.is_manager():
            messages.warning(request, "You can't deactivate a manager account.")
        else:
            employee.is_active = not employee.is_active
            employee.save()
            if employee.is_active:
                log_action(request.user, AuditLog.Action.EMPLOYEE_ACTIVATED, employee.username[:20])
                messages.success(request, f"{employee.get_full_name()} can sign in again.")
            else:
                log_action(request.user, AuditLog.Action.EMPLOYEE_DEACTIVATED, employee.username[:20])
                messages.success(request, f"{employee.get_full_name()} was deactivated and can't sign in.")

    return redirect("organizations:employees_view")


@login_required
def settings_view(request: HttpRequest):
    organization = get_user_organization(request.user)
    if organization is None or not request.user.has_perm("organizations.change_organization"):
        return render(request, "403.html", status=403)

    if request.method == "POST":
        form = OrganizationForm(request.POST, instance=organization)
        if form.is_valid():
            form.save()
            log_action(request.user, AuditLog.Action.ORGANIZATION_UPDATED)
            messages.success(request, "Your organization settings were saved.")
            return redirect("organizations:settings_view")
    else:
        form = OrganizationForm(instance=organization)

    return render(request, "organizations/settings.html", {"form": form})



@login_required
def activity_view(request: HttpRequest):
    organization = get_user_organization(request.user)
    if organization is None or not request.user.has_perm("organizations.view_auditlog"):
        return render(request, "403.html", status=403)

    logs = organization.audit_logs.select_related("user")

    selected_action = request.GET.get("action", "")
    if selected_action in AuditLog.Action.values:
        logs = logs.filter(action=selected_action)

    paginator = Paginator(logs, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(request, "organizations/activity.html", {
        "page_obj": page_obj,
        "actions": AuditLog.Action.choices,
        "selected_action": selected_action,
    })