from django.shortcuts import render, redirect
from django.http import HttpRequest
from django.utils.http import url_has_allowed_host_and_scheme
from django.contrib.auth.models import User, Group
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import IntegrityError, transaction
from organizations.models import Organization, Membership, AuditLog, OrganizationChangeRequest
from organizations.utils import get_user_organization, log_action
from .forms import OrganizationSignUpForm, SignInForm, ProfileForm, AvatarForm, ChangePasswordForm
from .models import Profile
from main.translate import text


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
                        region=data["organization_region"],
                        city=data["organization_city"],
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

                messages.success(request, text("organization_was_created_sign"))
                return redirect("accounts:sign_in_view")
            except IntegrityError:
                messages.error(request, text("username_already_taken_try"))
            except Exception:
                messages.error(request, text("organization_was_not_created"))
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
            messages.success(request, text("welcome_back").format(name=user.first_name or user.username))
            if user.is_superuser:
                pending = OrganizationChangeRequest.objects.filter(status=OrganizationChangeRequest.Status.PENDING).count()
                if pending:
                    messages.info(request, text("pending_requests_alert").format(count=pending))
            return redirect(get_next_url(request))
    else:
        form = SignInForm(request)

    return render(request, "accounts/sign_in.html", {"form": form, "next": request.GET.get("next", "")})


def log_out_view(request: HttpRequest):
    if request.method == "POST":
        logout(request)
        messages.success(request, text("signed_out"))
    return redirect("main:home_view")


@login_required
def profile_view(request: HttpRequest):
    organization = get_user_organization(request.user)
    is_manager = organization is not None and request.user.membership.is_manager()
    return render(request, "accounts/profile.html", {"organization": organization, "is_manager": is_manager})


@login_required
def update_profile_view(request: HttpRequest):
    profile, created = Profile.objects.get_or_create(user=request.user)
    old_avatar = profile.avatar.name

    if request.method == "POST":
        form = ProfileForm(request.POST, instance=request.user)
        avatar_form = AvatarForm(request.POST, request.FILES, instance=profile)
        if form.is_valid() and avatar_form.is_valid():
            form.save()
            profile = avatar_form.save(commit=False)
            if avatar_form.cleaned_data["remove_avatar"] and "avatar" not in request.FILES:
                profile.avatar = None
            profile.save()
            if old_avatar and old_avatar != profile.avatar.name:
                profile.avatar.storage.delete(old_avatar)
            messages.success(request, text("profile_was_updated"))
            return redirect("accounts:profile_view")
    else:
        form = ProfileForm(instance=request.user)
        avatar_form = AvatarForm(instance=profile)

    return render(request, "accounts/update_profile.html", {"form": form, "avatar_form": avatar_form})


@login_required
def change_password_view(request: HttpRequest):
    if request.method == "POST":
        form = ChangePasswordForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, text("password_was_changed"))
            return redirect("accounts:profile_view")
    else:
        form = ChangePasswordForm(request.user)

    return render(request, "accounts/change_password.html", {"form": form})
