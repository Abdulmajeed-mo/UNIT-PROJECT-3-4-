from django.shortcuts import render, redirect
from django.http import HttpRequest
from django.utils.http import url_has_allowed_host_and_scheme
from django.contrib.auth.models import User, Group
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import IntegrityError, transaction
from organizations.models import Organization, Membership, AuditLog
from organizations.utils import get_user_organization, log_action
from .forms import OrganizationSignUpForm, SignInForm, ProfileForm, ChangePasswordForm


def get_next_url(request: HttpRequest):
    next_url = request.POST.get("next") or request.GET.get("next", "")
    if url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return next_url
    return "dashboard:dashboard_view"


def sign_up_view(request: HttpRequest):
    if request.user.is_authenticated:
        return redirect("dashboard:dashboard_view")

    if request.method == "POST":
        form = OrganizationSignUpForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            try:
                with transaction.atomic():
                    organization = Organization.objects.create(
                        name=data["organization_name"],
                        organization_type=data["organization_type"],
                        email=data["organization_email"],
                    )
                    user = User.objects.create_user(
                        username=data["username"],
                        email=data["email"],
                        password=data["password"],
                        first_name=data["first_name"],
                        last_name=data["last_name"],
                    )
                    Membership.objects.create(user=user, organization=organization)
                    managers, created = Group.objects.get_or_create(name="Managers")
                    user.groups.add(managers)
                    log_action(user, AuditLog.Action.ORGANIZATION_REGISTERED)

                messages.success(request, "Your organization was created. Sign in to start.")
                return redirect("accounts:sign_in_view")
            except IntegrityError:
                messages.error(request, "This username is already taken. Try another one.")
            except Exception:
                messages.error(request, "Your organization was not created. Try again.")
    else:
        form = OrganizationSignUpForm()

    return render(request, "accounts/sign_up.html", {"form": form})


def sign_in_view(request: HttpRequest):
    if request.user.is_authenticated:
        return redirect("dashboard:dashboard_view")

    if request.method == "POST":
        form = SignInForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Welcome back, {user.first_name or user.username}.")
            return redirect(get_next_url(request))
    else:
        form = SignInForm(request)

    return render(request, "accounts/sign_in.html", {"form": form, "next": request.GET.get("next", "")})


def log_out_view(request: HttpRequest):
    if request.method == "POST":
        logout(request)
        messages.success(request, "You signed out.")
    return redirect("main:home_view")


@login_required
def profile_view(request: HttpRequest):
    organization = get_user_organization(request.user)
    is_manager = organization is not None and request.user.membership.is_manager()
    return render(request, "accounts/profile.html", {"organization": organization, "is_manager": is_manager})


@login_required
def update_profile_view(request: HttpRequest):
    if request.method == "POST":
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile was updated.")
            return redirect("accounts:profile_view")
    else:
        form = ProfileForm(instance=request.user)

    return render(request, "accounts/update_profile.html", {"form": form})


@login_required
def change_password_view(request: HttpRequest):
    if request.method == "POST":
        form = ChangePasswordForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "Your password was changed.")
            return redirect("accounts:profile_view")
    else:
        form = ChangePasswordForm(request.user)

    return render(request, "accounts/change_password.html", {"form": form})
