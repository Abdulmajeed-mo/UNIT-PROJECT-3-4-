import os
import shutil
import tempfile
from datetime import timedelta
from io import BytesIO, StringIO
from unittest.mock import patch

from PIL import Image
from django.contrib.auth.models import Group, User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from main.translate import TEXTS
from organizations.models import Membership, Organization
from .models import LoginOTP, Profile

MEDIA_ROOT = tempfile.mkdtemp()
PASSWORD = "Strong-pass-2026"


def make_image(name="photo.png", size=(60, 60), noise=False):
    if noise:
        image = Image.frombytes("RGB", size, os.urandom(size[0] * size[1] * 3))
    else:
        image = Image.new("RGB", size, "green")
    buffer = BytesIO()
    image.save(buffer, "PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


def sign_up_data(**changes):
    data = {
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
    }
    data.update(changes)
    return data


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class AccountTests(TestCase):

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        call_command("setup_roles", stdout=StringIO())
        self.client.post(reverse("accounts:sign_up_view"), sign_up_data())
        self.manager = User.objects.get(username="sara")
        self.organization = Organization.objects.get(name="Al Noor Motors")
        self.employee = User.objects.create_user("khalid", email="khalid@noor.test", password=PASSWORD, first_name="Khalid")
        Membership.objects.create(user=self.employee, organization=self.organization)
        self.employee.groups.add(Group.objects.get(name="Employees"))

    def profile_data(self, user, **changes):
        data = {"first_name": user.first_name or "Name", "last_name": "Ahmed", "email": user.email}
        data.update(changes)
        return data

    def test_sign_up_saves_region_and_city(self):
        self.assertEqual(self.organization.region, "riyadh")
        self.assertEqual(self.organization.city, "riyadh")
        self.assertTrue(self.manager.groups.filter(name="Managers").exists())

    def test_sign_up_requires_region_and_city(self):
        response = self.client.post(reverse("accounts:sign_up_view"), sign_up_data(
            organization_name="No City Motors", username="noura", email="noura@test.test",
            organization_region="", organization_city="",
        ))
        self.assertEqual(response.status_code, 200)
        self.assertIn("organization_region", response.context["form"].errors)
        self.assertIn("organization_city", response.context["form"].errors)
        self.assertFalse(Organization.objects.filter(name="No City Motors").exists())

    @patch("accounts.otp_service.send_otp_email", return_value=True)
    def test_sign_in_and_sign_out(self, send_email):
        response = self.client.post(reverse("accounts:sign_in_view"), {"username": "sara", "password": PASSWORD})
        self.assertRedirects(response, reverse("accounts:sign_in_view"))
        code = send_email.call_args.args[1]
        response = self.client.post(reverse("accounts:verify_otp_view"), {"code": code})
        self.assertRedirects(response, reverse("dashboard:dashboard_view"))
        response = self.client.post(reverse("accounts:log_out_view"))
        self.assertRedirects(response, reverse("main:home_view"))

    def test_profile_page_for_manager_and_employee(self):
        for user, role in ((self.manager, "Manager"), (self.employee, "Employee")):
            self.client.force_login(user)
            response = self.client.get(reverse("accounts:profile_view"))
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, f"@{user.username}")
            self.assertContains(response, role)

    def test_account_menu_has_profile_link(self):
        self.client.force_login(self.employee)
        response = self.client.get(reverse("dashboard:dashboard_view"))
        self.assertContains(response, 'class="dropdown-menu dropdown-menu-end"')
        self.assertContains(response, reverse("accounts:profile_view"))

    def test_initials_shown_without_photo(self):
        self.client.force_login(self.manager)
        response = self.client.get(reverse("accounts:profile_view"))
        self.assertContains(response, '<span class="avatar avatar-lg" aria-hidden="true">S</span>', html=True)

    def test_upload_avatar(self):
        self.client.force_login(self.employee)
        response = self.client.post(reverse("accounts:update_profile_view"), {**self.profile_data(self.employee), "avatar": make_image()})
        self.assertRedirects(response, reverse("accounts:profile_view"))
        profile = Profile.objects.get(user=self.employee)
        self.assertTrue(profile.avatar.name.startswith("avatars/"))
        self.assertTrue(os.path.exists(profile.avatar.path))
        self.assertContains(self.client.get(reverse("accounts:profile_view")), profile.avatar.url)

    def test_avatar_too_large(self):
        self.client.force_login(self.manager)
        response = self.client.post(reverse("accounts:update_profile_view"), {**self.profile_data(self.manager), "avatar": make_image(size=(1100, 1100), noise=True)})
        self.assertEqual(response.status_code, 200)
        self.assertIn("avatar", response.context["avatar_form"].errors)
        self.assertFalse(Profile.objects.get(user=self.manager).avatar)

    def test_avatar_must_be_an_image(self):
        self.client.force_login(self.manager)
        fake = SimpleUploadedFile("photo.png", b"not an image", content_type="image/png")
        response = self.client.post(reverse("accounts:update_profile_view"), {**self.profile_data(self.manager), "avatar": fake})
        self.assertEqual(response.status_code, 200)
        self.assertIn("avatar", response.context["avatar_form"].errors)

    def test_edit_profile_page_has_photo_crop(self):
        self.client.force_login(self.manager)
        response = self.client.get(reverse("accounts:update_profile_view"))
        self.assertContains(response, 'class="photo-crop mb-4" hidden')
        self.assertContains(response, "cropperjs@1.6.2/dist/cropper.min.js")
        self.assertContains(response, "js/photo_crop.js")

    def test_upload_cropped_jpeg(self):
        self.client.force_login(self.manager)
        buffer = BytesIO()
        Image.new("RGB", (512, 512), "white").save(buffer, "JPEG", quality=90)
        photo = SimpleUploadedFile("photo.jpg", buffer.getvalue(), content_type="image/jpeg")
        response = self.client.post(reverse("accounts:update_profile_view"), {**self.profile_data(self.manager), "avatar": photo})
        self.assertRedirects(response, reverse("accounts:profile_view"))
        with Image.open(Profile.objects.get(user=self.manager).avatar.path) as saved:
            self.assertEqual(saved.size, (512, 512))

    def test_replacing_avatar_deletes_old_file(self):
        self.client.force_login(self.manager)
        url = reverse("accounts:update_profile_view")
        self.client.post(url, {**self.profile_data(self.manager), "avatar": make_image("first.png")})
        old_path = Profile.objects.get(user=self.manager).avatar.path
        self.client.post(url, {**self.profile_data(self.manager), "avatar": make_image("second.png")})
        self.assertFalse(os.path.exists(old_path))
        self.assertIn("second", Profile.objects.get(user=self.manager).avatar.name)

    def test_remove_avatar(self):
        self.client.force_login(self.manager)
        url = reverse("accounts:update_profile_view")
        self.client.post(url, {**self.profile_data(self.manager), "avatar": make_image()})
        path = Profile.objects.get(user=self.manager).avatar.path
        self.client.post(url, {**self.profile_data(self.manager), "remove_avatar": "on"})
        self.assertFalse(Profile.objects.get(user=self.manager).avatar)
        self.assertFalse(os.path.exists(path))

    def test_password_fields_have_show_button(self):
        pages = (
            (reverse("accounts:sign_in_view"), None, 1),
            (reverse("accounts:sign_up_view"), None, 2),
            (reverse("accounts:change_password_view"), self.employee, 3),
        )
        for url, user, count in pages:
            if user:
                self.client.force_login(user)
            response = self.client.get(url)
            self.assertContains(response, 'class="btn btn-outline-secondary password-toggle"', count=count)
            self.assertContains(response, "js/password_toggle.js")

    def test_change_password(self):
        self.client.force_login(self.employee)
        response = self.client.post(reverse("accounts:change_password_view"), {
            "old_password": PASSWORD,
            "new_password1": "Another-pass-2026",
            "new_password2": "Another-pass-2026",
        })
        self.assertRedirects(response, reverse("accounts:profile_view"))
        self.employee.refresh_from_db()
        self.assertTrue(self.employee.check_password("Another-pass-2026"))


@patch("accounts.otp_service.send_otp_email", return_value=True)
class LoginOTPTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user("noura", email="noura@noor.test", password=PASSWORD)

    def sign_in(self):
        return self.client.post(reverse("accounts:sign_in_view"), {"username": "noura", "password": PASSWORD})

    def verify(self, code):
        return self.client.post(reverse("accounts:verify_otp_view"), {"code": code})

    def test_password_alone_does_not_sign_in(self, send_email):
        self.sign_in()
        self.assertEqual(send_email.call_args.args[0], "noura@noor.test")
        response = self.client.get(reverse("accounts:sign_in_view"))
        self.assertContains(response, 'id="otpSentModal"')
        self.assertContains(response, "n***@noor.test")
        response = self.client.get(reverse("dashboard:dashboard_view"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:sign_in_view"), response.url)

    def test_code_is_saved_hashed_for_five_minutes(self, send_email):
        self.sign_in()
        code = send_email.call_args.args[1]
        otp = LoginOTP.objects.get(user=self.user)
        self.assertRegex(code, r"^[0-9]{6}$")
        self.assertNotIn(code, otp.code_hash)
        self.assertAlmostEqual((otp.expires_at - timezone.now()).total_seconds(), 300, delta=5)

    def test_wrong_code_until_attempt_limit(self, send_email):
        self.sign_in()
        code = send_email.call_args.args[1]
        wrong = "000000" if code != "000000" else "111111"
        response = self.verify(wrong)
        self.assertContains(response, TEXTS["en"]["otp_invalid_code"])
        for _ in range(4):
            self.verify(wrong)
        response = self.verify(code)
        self.assertContains(response, TEXTS["en"]["otp_attempt_limit"])
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_expired_code_is_refused(self, send_email):
        self.sign_in()
        code = send_email.call_args.args[1]
        LoginOTP.objects.filter(user=self.user).update(expires_at=timezone.now() - timedelta(seconds=1))
        response = self.verify(code)
        self.assertContains(response, TEXTS["en"]["otp_expired"])
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_resend_waits_a_minute_and_replaces_the_code(self, send_email):
        self.sign_in()
        first_code = send_email.call_args.args[1]
        response = self.client.post(reverse("accounts:resend_otp_view"), follow=True)
        self.assertContains(response, TEXTS["en"]["otp_wait_before_resend"])
        LoginOTP.objects.filter(user=self.user).update(last_sent_at=timezone.now() - timedelta(seconds=61))
        self.client.post(reverse("accounts:resend_otp_view"))
        self.assertEqual(send_email.call_count, 2)
        second_code = send_email.call_args.args[1]
        if second_code != first_code:
            response = self.verify(first_code)
            self.assertContains(response, TEXTS["en"]["otp_invalid_code"])
        response = self.verify(second_code)
        self.assertRedirects(response, reverse("dashboard:dashboard_view"), fetch_redirect_response=False)
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.pk)

    def test_failed_email_keeps_user_signed_out(self, send_email):
        send_email.return_value = False
        response = self.sign_in()
        self.assertContains(response, TEXTS["en"]["otp_send_failed"])
        self.assertNotIn("pending_login", self.client.session)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_cancel_ends_the_verification(self, send_email):
        self.sign_in()
        code = send_email.call_args.args[1]
        self.client.post(reverse("accounts:cancel_otp_view"))
        response = self.verify(code)
        self.assertRedirects(response, reverse("accounts:sign_in_view"))
        self.assertNotIn("_auth_user_id", self.client.session)


@patch("accounts.otp_service.send_otp_email", return_value=True)
class SignInLimitTests(TestCase):

    def setUp(self):
        cache.clear()
        User.objects.create_user("noura", email="noura@noor.test", password=PASSWORD)

    def sign_in(self, password):
        return self.client.post(reverse("accounts:sign_in_view"), {"username": "noura", "password": password})

    def test_five_wrong_passwords_lock_sign_in(self, send_email):
        for _ in range(5):
            self.sign_in("wrong-password")
        response = self.sign_in(PASSWORD)
        self.assertContains(response, TEXTS["en"]["sign_in_locked"])
        send_email.assert_not_called()

    def test_correct_password_clears_failures(self, send_email):
        for _ in range(4):
            self.sign_in("wrong-password")
        response = self.sign_in(PASSWORD)
        self.assertRedirects(response, reverse("accounts:sign_in_view"))
        self.client.post(reverse("accounts:cancel_otp_view"))
        LoginOTP.objects.update(last_sent_at=timezone.now() - timedelta(seconds=61))
        for _ in range(4):
            self.sign_in("wrong-password")
        response = self.sign_in(PASSWORD)
        self.assertRedirects(response, reverse("accounts:sign_in_view"))
        self.assertEqual(send_email.call_count, 2)
