from django.shortcuts import render, redirect
from django.http import HttpRequest
from django.utils.http import url_has_allowed_host_and_scheme
from django.contrib.auth.models import User, Group
from django.contrib.auth import login, logout
from django.contrib import messages
from django.db import IntegrityError, transaction
from organizations.models import Organization, Membership, AuditLog
from organizations.utils import log_action
from .forms import OrganizationSignUpForm, SignInForm


def get_next_url(request: HttpRequest):
    next_url = request.POST.get("next") or request.GET.get("next", "")
    if url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return next_url
    return "main:home_view"


def sign_up_view(request: HttpRequest):
    if request.user.is_authenticated:
        return redirect("main:home_view")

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
        return redirect("main:home_view")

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