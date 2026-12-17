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

from django.conf import settings
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .otp_service import issue_login_otp, verify_login_otp
from .models import LoginOTP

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

@never_cache
def sign_in_view(request: HttpRequest):

    if request.user.is_authenticated:
        return redirect("dashboard:dashboard_view")

    next_url = request.POST.get("next") or request.GET.get("next", "")

    if request.method == "POST":

        form = SignInForm(request, data=request.POST)

        if form.is_valid():

            user = form.get_user()

            challenge_id, error = issue_login_otp(user)

            if error:
                form.add_error(None, text(f"otp_{error}"))

            else:
                request.session.cycle_key()

                request.session["pending_login"] = {
                    "user_id": user.pk,
                    "challenge_id": challenge_id,
                    "backend": user.backend,
                    "email": user.email,
                    "auth_hash": user.get_session_auth_hash(),
                    "created_at": timezone.now().timestamp(),
                    "next": get_next_url(request),
                }

                return redirect("accounts:sign_in_view")
            

    else:
        form = SignInForm(request)

    pending, user = get_pending_login(request)

    return render(request, "accounts/sign_in.html", {
        "form": form,
        "next": next_url,
        "show_otp_modal": pending is not None and request.method == "GET",
        "masked_email": mask_email(user.email) if user else "",
    })


def mask_email(email):

    name, separator, domain = email.partition("@")

    if not separator:
        return "***"

    return f"{name[:1]}***@{domain}"


def get_pending_login(request):

    pending = request.session.get("pending_login")

    if not pending:
        return None, None

    user = User.objects.filter(
        pk=pending["user_id"],
        is_active=True
    ).first()

    elapsed = timezone.now().timestamp() - pending["created_at"]

    if (
        not user
        or elapsed > 900
        or pending["email"] != user.email
        or pending["backend"] not in settings.AUTHENTICATION_BACKENDS
        or not constant_time_compare(
            pending["auth_hash"],
            user.get_session_auth_hash()
        )
    ):
        request.session.pop("pending_login", None)
        return None, None

    return pending, user


@never_cache
def verify_otp_view(request):

    if request.user.is_authenticated:
        return redirect("dashboard:dashboard_view")

    pending, user = get_pending_login(request)

    if not pending:
        return redirect("accounts:sign_in_view")

    error = None

    if request.method == "POST":

        code = request.POST.get("code", "").strip()

        result = verify_login_otp(
            user,
            pending["challenge_id"],
            code
        )

        if result == "verified":

            request.session.pop("pending_login", None)

            login(request, user, backend=pending["backend"])

            messages.success(
                request,
                text("welcome_back").format(
                    name=user.first_name or user.username
                )
            )

            if user.is_superuser:

                count = OrganizationChangeRequest.objects.filter(
                    status=OrganizationChangeRequest.Status.PENDING
                ).count()

                if count:
                    messages.info(
                        request,
                        text("pending_requests_alert").format(count=count)
                    )

            next_url = pending["next"]

            if url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure()
            ):
                return redirect(next_url)

            return redirect("dashboard:dashboard_view")

        if result == "invalid_session":
            request.session.pop("pending_login", None)
            return redirect("accounts:sign_in_view")

        error = text(f"otp_{result}")

    return render(request, "accounts/verify_otp.html", {
        "masked_email": mask_email(user.email),
        "error": error,
    })


@require_POST
@never_cache
def resend_otp_view(request):

    if request.user.is_authenticated:
        return redirect("dashboard:dashboard_view")

    pending, user = get_pending_login(request)

    if not pending:
        return redirect("accounts:sign_in_view")

    challenge_id, error = issue_login_otp(
        user,
        previous_challenge=pending["challenge_id"]
    )

    if error:

        messages.error(request, text(f"otp_{error}"))

        if error in ("invalid_session", "send_failed"):
            request.session.pop("pending_login", None)
            return redirect("accounts:sign_in_view")

    else:

        pending["challenge_id"] = challenge_id
        request.session["pending_login"] = pending

        messages.success(request, text("otp_resent"))

    return redirect("accounts:verify_otp_view")



@require_POST
def cancel_otp_view(request):

    pending = request.session.pop("pending_login", None)

    if pending:

        LoginOTP.objects.filter(
            user_id=pending["user_id"],
            challenge_id=pending["challenge_id"],
            is_used=False
        ).update(
            is_used=True,
            code_hash=""
        )

    return redirect("accounts:sign_in_view")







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
