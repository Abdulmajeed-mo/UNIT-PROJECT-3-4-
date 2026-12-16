from django.shortcuts import render, redirect
from django.core.paginator import Paginator
from django.http import HttpRequest
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User, Group
from django.contrib import messages
from django.db import IntegrityError, transaction
from .models import Membership, AuditLog, OrganizationChangeRequest
from .forms import EmployeeForm, OrganizationForm
from .utils import get_user_organization, log_action, review_change_request
from main.translate import text


@login_required
def employees_view(request: HttpRequest):
    organization = get_user_organization(request.user)
    if organization is None or not request.user.has_perm("organizations.view_membership"):
        return render(request, "403.html", status=403)

    memberships = organization.memberships.select_related("user__profile").order_by("user__first_name")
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

                messages.success(request, text("employee_added_message").format(name=employee.get_full_name()))
                return redirect("organizations:employees_view")
            except IntegrityError:
                messages.error(request, text("username_already_taken_try"))
            except Exception:
                messages.error(request, text("employee_was_not_added"))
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
            messages.warning(request, text("cant_deactivate_manager_account"))
        else:
            employee.is_active = not employee.is_active
            employee.save()
            if employee.is_active:
                log_action(request.user, AuditLog.Action.EMPLOYEE_ACTIVATED, employee.username[:20])
                messages.success(request, text("employee_activated_message").format(name=employee.get_full_name()))
            else:
                log_action(request.user, AuditLog.Action.EMPLOYEE_DEACTIVATED, employee.username[:20])
                messages.success(request, text("employee_deactivated_message").format(name=employee.get_full_name()))

    return redirect("organizations:employees_view")



@login_required
def delete_employee_view(request: HttpRequest, membership_id: int):
    organization = get_user_organization(request.user)
    if organization is None or not request.user.has_perm("organizations.delete_membership"):
        return render(request, "403.html", status=403)

    try:
        membership = organization.memberships.select_related("user").get(pk=membership_id)
    except Membership.DoesNotExist:
        return render(request, "404.html", status=404)

    if request.method == "POST":
        employee = membership.user
        name = employee.get_full_name() or employee.username
        if membership.is_manager():
            messages.warning(request, text("cant_delete_manager"))
        elif employee.inquiries.exists():
            messages.warning(request, text("employee_has_inquiries").format(name=name))
        else:
            username = employee.username
            employee.delete()
            log_action(request.user, AuditLog.Action.EMPLOYEE_DELETED, username[:20])
            messages.success(request, text("employee_deleted_message").format(name=name))

    return redirect("organizations:employees_view")

@login_required
def settings_view(request: HttpRequest):
    organization = get_user_organization(request.user)
    if organization is None or not request.user.has_perm("organizations.change_organization"):
        return render(request, "403.html", status=403)

    if request.method == "POST":
        form = OrganizationForm(request.POST, instance=organization)
        if form.is_valid():
            if form.has_changed():
                data = form.cleaned_data
                OrganizationChangeRequest.objects.update_or_create(
                    organization=organization,
                    status=OrganizationChangeRequest.Status.PENDING,
                    defaults={
                        "requested_by": request.user,
                        "name": data["name"],
                        "organization_type": data["organization_type"],
                        "email": data["email"],
                        "region": data["region"],
                        "city": data["city"],
                    },
                )
                log_action(request.user, AuditLog.Action.ORGANIZATION_CHANGE_REQUESTED)
                messages.success(request, text("change_request_sent"))
            else:
                messages.info(request, text("no_changes"))
            return redirect("organizations:settings_view")
    else:
        form = OrganizationForm(instance=organization)

    latest_request = organization.change_requests.first()
    return render(request, "organizations/settings.html", {"form": form, "latest_request": latest_request})


@login_required
def activity_view(request: HttpRequest):
    organization = get_user_organization(request.user)
    if organization is None or not request.user.has_perm("organizations.view_auditlog"):
        return render(request, "403.html", status=403)

    logs = organization.audit_logs.select_related("user__profile")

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


@login_required
def change_requests_view(request: HttpRequest):
    if not request.user.is_superuser:
        return render(request, "403.html", status=403)

    pending = OrganizationChangeRequest.objects.filter(status=OrganizationChangeRequest.Status.PENDING).select_related("organization", "requested_by")
    reviewed = OrganizationChangeRequest.objects.exclude(status=OrganizationChangeRequest.Status.PENDING).select_related("organization")[:10]
    return render(request, "organizations/change_requests.html", {"pending": pending, "reviewed": reviewed})


@login_required
def review_change_request_view(request: HttpRequest, request_id: int):
    if not request.user.is_superuser:
        return render(request, "403.html", status=403)

    try:
        change_request = OrganizationChangeRequest.objects.select_related("organization").get(pk=request_id, status=OrganizationChangeRequest.Status.PENDING)
    except OrganizationChangeRequest.DoesNotExist:
        return render(request, "404.html", status=404)

    if request.method == "POST":
        approve = request.POST.get("decision") == "approve"
        review_change_request(change_request, request.user, approve)
        if approve:
            messages.success(request, text("request_approved_message").format(name=change_request.organization.name))
        else:
            messages.warning(request, text("request_rejected_message").format(name=change_request.organization.name))

    return redirect("organizations:change_requests_view")
