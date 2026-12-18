from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile
from organizations.models import Organization
from .models import Profile
from main.translate import text, text_lazy


class BootstrapFormMixin:

    def add_bootstrap_classes(self):
        for field in self.fields.values():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs["class"] = "form-select"
            else:
                field.widget.attrs["class"] = "form-control"


class OrganizationSignUpForm(BootstrapFormMixin, forms.Form):
    organization_name = forms.CharField(label=text_lazy("organization_name"), max_length=150)
    organization_type = forms.ChoiceField(label=text_lazy("organization_type"), choices=Organization.OrganizationType.choices)
    organization_email = forms.EmailField(label=text_lazy("organization_email"))
    organization_region = forms.ChoiceField(label=text_lazy("region"), choices=[("", text_lazy("choose_region"))] + Organization.Region.choices)
    organization_city = forms.ChoiceField(label=text_lazy("city"), choices=[("", text_lazy("choose_city"))] + Organization.City.choices)
    first_name = forms.CharField(label=text_lazy("first_name"), max_length=150)
    last_name = forms.CharField(label=text_lazy("last_name"), max_length=150)
    username = forms.CharField(label=text_lazy("username"), max_length=150, validators=[UnicodeUsernameValidator()])
    email = forms.EmailField(label=text_lazy("email"))
    password = forms.CharField(label=text_lazy("password"), widget=forms.PasswordInput)
    confirm_password = forms.CharField(label=text_lazy("confirm_password"), widget=forms.PasswordInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.add_bootstrap_classes()

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError(text("username_already_taken_try"))
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError(text("email_already_registered_try"))
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password and confirm_password and password != confirm_password:
            self.add_error("confirm_password", text("passwords_dont_match"))

        if password:
            user = User(
                username=cleaned_data.get("username", ""),
                email=cleaned_data.get("email", ""),
                first_name=cleaned_data.get("first_name", ""),
                last_name=cleaned_data.get("last_name", ""),
            )
            try:
                validate_password(password, user=user)
            except ValidationError as error:
                self.add_error("password", error)

        return cleaned_data


SIGN_IN_ATTEMPTS = 5
SIGN_IN_LOCK_SECONDS = 15 * 60


class SignInForm(BootstrapFormMixin, AuthenticationForm):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.add_bootstrap_classes()

    def clean(self):
        key = "sign_in_failures:" + self.data.get("username", "").strip().lower()
        failures = cache.get(key, 0)

        if failures >= SIGN_IN_ATTEMPTS:
            raise ValidationError(text("sign_in_locked"), code="locked")

        try:
            cleaned_data = super().clean()
        except ValidationError:
            cache.set(key, failures + 1, SIGN_IN_LOCK_SECONDS)
            raise

        cache.delete(key)
        return cleaned_data


class ProfileForm(BootstrapFormMixin, forms.ModelForm):

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.required = True
        self.add_bootstrap_classes()

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise ValidationError(text("email_already_registered_try"))
        return email


class AvatarForm(BootstrapFormMixin, forms.ModelForm):
    remove_avatar = forms.BooleanField(label=text_lazy("remove_photo"), required=False)

    class Meta:
        model = Profile
        fields = ["avatar"]
        labels = {"avatar": text_lazy("profile_photo")}
        widgets = {"avatar": forms.FileInput(attrs={"accept": "image/png, image/jpeg"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.add_bootstrap_classes()
        self.fields["remove_avatar"].widget.attrs["class"] = "form-check-input"

    def clean_avatar(self):
        avatar = self.cleaned_data.get("avatar")
        if isinstance(avatar, UploadedFile) and avatar.size > 2 * 1024 * 1024:
            raise ValidationError(text("photo_too_large"))
        return avatar


class ChangePasswordForm(BootstrapFormMixin, PasswordChangeForm):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["old_password"].label = text("current_password")
        self.fields["new_password2"].label = text("confirm_new_password")
        self.add_bootstrap_classes()
