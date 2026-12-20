from django import forms
from django.utils import timezone

from accounts.forms import BootstrapFormMixin
from main.translate import text, text_lazy

from .models import Inquiry


class InquiryForm(BootstrapFormMixin, forms.ModelForm):
    document_type = forms.ChoiceField(
        required=False,
        label=text_lazy("document_type"),
        choices=[
            ("", text_lazy("select_document_type")),
            ("driving_license", text_lazy("document_option_driving_license")),
            ("vehicle_registration", text_lazy("document_option_vehicle_registration")),
            ("insurance_policy", text_lazy("document_option_insurance_policy")),
            ("inspection_certificate", text_lazy("document_option_inspection_certificate")),
        ]
    )

    class Meta:
        model = Inquiry

        fields = [
            'inquiry_type',
            'national_id',
            'date_of_birth',
            'sequence_number',
            'plate_number',
            'plate_letters',
            'document_number',
            'document_type',
        ]

        labels = {
            'inquiry_type': text_lazy("verification_type"),
            'national_id': text_lazy("national_id"),
            'date_of_birth': text_lazy("date_birth"),
            'sequence_number': text_lazy("sequence_number"),
            'plate_number': text_lazy("plate_number"),
            'plate_letters': text_lazy("plate_letters"),
            'document_number': text_lazy("document_number"),
            'document_type': text_lazy("document_type"),
        }

        widgets = {
            'date_of_birth': forms.DateInput(
                attrs={
                    'dir': 'ltr',
                    'placeholder': 'YYYY-MM-DD',
                    'inputmode': 'numeric',
                    'maxlength': '10',
                    'autocomplete': 'off',
                },
                format='%Y-%m-%d'
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['inquiry_type'].choices = Inquiry.InquiryType.choices
        self.add_bootstrap_classes()

    # التحقق من صحة رقم الهوية
    def clean_national_id(self):
        national_id = self.cleaned_data['national_id']

        if (
            len(national_id) != 10
            or not national_id.isascii()
            or not national_id.isdigit()
            or national_id[0] not in ('1', '2')
        ):
            raise forms.ValidationError(text("enter_valid_national_id"))

        return national_id

    # التحقق من تاريخ الميلاد
    def clean_date_of_birth(self):
        date_of_birth = self.cleaned_data['date_of_birth']

        if date_of_birth > timezone.localdate():
            raise forms.ValidationError(text("date_birth_cannot_future"))

        return date_of_birth

    # التحقق من الرقم التسلسلي للمركبة
    def clean_sequence_number(self):
        sequence_number = self.cleaned_data['sequence_number']

        if sequence_number and (
            not sequence_number.isascii()
            or not sequence_number.isdigit()
            or len(sequence_number) > 20
        ):
            raise forms.ValidationError(text("invalid_sequence_number"))

        return sequence_number

    # التحقق من رقم اللوحة
    def clean_plate_number(self):
        plate_number = self.cleaned_data['plate_number']

        if plate_number and (
            not plate_number.isascii()
            or not plate_number.isdigit()
            or len(plate_number) > 4
        ):
            raise forms.ValidationError(text("invalid_plate_number"))

        return plate_number

    # التحقق من حروف اللوحة
    def clean_plate_letters(self):
        plate_letters = self.cleaned_data['plate_letters']

        if plate_letters and (
            len(plate_letters) != 3
            or not plate_letters.isalpha()
        ):
            raise forms.ValidationError(text("invalid_plate_letters"))

        return plate_letters

    # التحقق من الحقول المطلوبة حسب نوع الاستعلام
    def clean(self):
        cleaned_data = super().clean()

        inquiry_type = cleaned_data.get('inquiry_type')
        sequence_number = cleaned_data.get('sequence_number')

        if inquiry_type == Inquiry.InquiryType.VEHICLE:
            plate_used = any(
                self.data.get(name, '').strip()
                for name in ('plate_number', 'plate_letters')
            )

            if sequence_number and plate_used:
                raise forms.ValidationError(
                    text("use_either_sequence_number")
                )

            if plate_used:
                needed = ('plate_number', 'plate_letters')
            else:
                needed = ('sequence_number',)

            for name in needed:
                if not cleaned_data.get(name) and not self.has_error(name):
                    self.add_error(name, text("field_required"))

        if inquiry_type == Inquiry.InquiryType.DOCUMENT:
            if not cleaned_data.get('document_number'):
                self.add_error('document_number', text("field_required"))

            if not cleaned_data.get('document_type'):
                self.add_error('document_type', text("field_required"))

        return cleaned_data
