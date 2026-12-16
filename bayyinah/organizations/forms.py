from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.exceptions import ValidationError
from accounts.forms import BootstrapFormMixin
from .models import Organization
from main.translate import text, text_lazy


class EmployeeForm(BootstrapFormMixin, forms.Form):
    first_name = forms.CharField(label=text_lazy("first_name"), max_length=150)
    last_name = forms.CharField(label=text_lazy("last_name"), max_length=150)
    username = forms.CharField(label=text_lazy("username"), max_length=150, validators=[UnicodeUsernameValidator()])
    email = forms.EmailField(label=text_lazy("email"))
    password = forms.CharField(label=text_lazy("temporary_password"), widget=forms.PasswordInput)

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


class OrganizationForm(BootstrapFormMixin, forms.ModelForm):

    class Meta:
        model = Organization
        fields = ["name", "organization_type", "email", "region", "city"]
        labels = {
            "name": text_lazy("organization_name"),
            "organization_type": text_lazy("organization_type"),
            "email": text_lazy("organization_email"),
            "region": text_lazy("region"),
            "city": text_lazy("city"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["organization_type"].choices = Organization.OrganizationType.choices
        self.fields["region"].choices = [("", text_lazy("choose_region"))] + Organization.Region.choices
        self.fields["city"].choices = [("", text_lazy("choose_city"))] + Organization.City.choices
        self.fields["region"].required = True
        self.fields["city"].required = True
        self.add_bootstrap_classes()
