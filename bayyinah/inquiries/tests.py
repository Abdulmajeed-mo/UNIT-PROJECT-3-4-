from datetime import timedelta
from unittest.mock import Mock, patch

import requests

from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from main.translate import text

from .forms import InquiryForm
from .models import Inquiry
from .services import yaqeen_request
from .utils import evaluate_verification


# اختبار منطق تقييم نتائج التحقق
class VerificationTests(SimpleTestCase):

    def setUp(self):
        self.today = timezone.localdate()
        self.valid_date = (
            self.today + timedelta(days=365)
        ).isoformat()

        self.expired_date = (
            self.today - timedelta(days=1)
        ).isoformat()

        self.review_date = (
            self.today + timedelta(days=30)
        ).isoformat()

    def make_response(self, details, found=True, match=True):
        return {
            'available': True,
            'status_code': 200,
            'data': {
                'found': found,
                'match': match,
                'data': details
            }
        }

    def test_valid_identity(self):
        response = self.make_response({
            'identity_expiry_date': self.valid_date
        })

        status, _ = evaluate_verification(
            response, Inquiry.InquiryType.IDENTITY
        )

        self.assertEqual(status, Inquiry.Status.VERIFIED)

    def test_valid_vehicle(self):
        response = self.make_response({
            'identity_expiry_date': self.valid_date,
            'registration_expiry_date': self.valid_date,
            'inspection_expiry_date': self.valid_date
        })

        status, _ = evaluate_verification(
            response, Inquiry.InquiryType.VEHICLE
        )

        self.assertEqual(status, Inquiry.Status.VERIFIED)

    def test_valid_document(self):
        response = self.make_response({
            'expiry_date': self.valid_date
        })

        status, _ = evaluate_verification(
            response, Inquiry.InquiryType.DOCUMENT
        )

        self.assertEqual(status, Inquiry.Status.VERIFIED)

    def test_expiring_document(self):
        response = self.make_response({
            'expiry_date': self.review_date
        })

        status, _ = evaluate_verification(
            response, Inquiry.InquiryType.DOCUMENT
        )

        self.assertEqual(status, Inquiry.Status.REVIEW)

    def test_expired_identity(self):
        response = self.make_response({
            'identity_expiry_date': self.expired_date
        })

        status, _ = evaluate_verification(
            response, Inquiry.InquiryType.IDENTITY
        )

        self.assertEqual(status, Inquiry.Status.FAILED)

    def test_identity_mismatch(self):
        response = self.make_response({}, match=False)

        status, _ = evaluate_verification(
            response, Inquiry.InquiryType.IDENTITY
        )

        self.assertEqual(status, Inquiry.Status.FAILED)

    def test_record_not_found(self):
        response = {
            'available': True,
            'status_code': 404,
            'data': {'found': False}
        }

        status, _ = evaluate_verification(
            response, Inquiry.InquiryType.IDENTITY
        )

        self.assertEqual(status, Inquiry.Status.FAILED)

    def test_service_unavailable(self):
        response = {'available': False}

        status, _ = evaluate_verification(
            response, Inquiry.InquiryType.IDENTITY
        )

        self.assertEqual(status, Inquiry.Status.UNAVAILABLE)

    def test_invalid_expiry_date(self):
        response = self.make_response({
            'identity_expiry_date': 'invalid-date'
        })

        status, _ = evaluate_verification(
            response, Inquiry.InquiryType.IDENTITY
        )

        self.assertEqual(status, Inquiry.Status.UNAVAILABLE)

    def test_missing_vehicle_expiry_date(self):
        response = self.make_response({
            'identity_expiry_date': self.valid_date,
            'registration_expiry_date': self.valid_date
        })

        status, _ = evaluate_verification(
            response, Inquiry.InquiryType.VEHICLE
        )

        self.assertEqual(status, Inquiry.Status.UNAVAILABLE)

    def test_missing_match_result(self):
        response = self.make_response({})
        del response['data']['match']

        status, _ = evaluate_verification(
            response, Inquiry.InquiryType.IDENTITY
        )

        self.assertEqual(status, Inquiry.Status.UNAVAILABLE)

    def test_invalid_response_data(self):
        response = {
            'available': True,
            'status_code': 200,
            'data': []
        }

        status, _ = evaluate_verification(
            response, Inquiry.InquiryType.IDENTITY
        )

        self.assertEqual(status, Inquiry.Status.UNAVAILABLE)


# اختبار الاتصال بخدمة يقين ومعالجة الأخطاء
class YaqeenServiceTests(SimpleTestCase):

    @patch('inquiries.services.requests.post')
    def test_invalid_api_key(self, mock_post):
        mock_post.return_value = Mock(status_code=401)

        response = yaqeen_request('identity/verify', {})

        self.assertFalse(response['available'])

    @patch('inquiries.services.requests.post')
    def test_server_error(self, mock_post):
        mock_post.return_value = Mock(status_code=500)

        response = yaqeen_request('identity/verify', {})

        self.assertFalse(response['available'])

    @patch('inquiries.services.requests.post')
    def test_connection_timeout(self, mock_post):
        mock_post.side_effect = requests.exceptions.Timeout

        response = yaqeen_request('identity/verify', {})

        self.assertFalse(response['available'])

    @patch('inquiries.services.requests.post')
    def test_invalid_json(self, mock_post):
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.side_effect = ValueError

        response = yaqeen_request('identity/verify', {})

        self.assertFalse(response['available'])

    @patch('inquiries.services.requests.post')
    def test_successful_request(self, mock_post):
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {
            'found': True,
            'match': True
        }

        response = yaqeen_request('identity/verify', {})

        self.assertTrue(response['available'])
        self.assertEqual(response['status_code'], 200)

    @patch('inquiries.services.requests.post')
    def test_bad_request(self, mock_post):
        mock_post.return_value.status_code = 400
        mock_post.return_value.json.return_value = {
            'error': 'Invalid data'
        }

        response = yaqeen_request('identity/verify', {})

        self.assertTrue(response['available'])
        self.assertEqual(response['status_code'], 400)


# اختبار البحث عن المركبة بالرقم التسلسلي أو اللوحة
class VehicleSearchFormTests(TestCase):

    def setUp(self):
        self.data = {
            'inquiry_type': Inquiry.InquiryType.VEHICLE,
            'national_id': '1000000006',
            'date_of_birth': '2000-01-13',
        }

    def test_search_by_plate(self):
        form = InquiryForm({**self.data, 'plate_number': '5786', 'plate_letters': 'قهح'})
        self.assertTrue(form.is_valid())

    def test_plate_needs_letters(self):
        form = InquiryForm({**self.data, 'plate_number': '5786'})
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['plate_letters'], [text("field_required")])
        self.assertNotIn('sequence_number', form.errors)

    def test_sequence_or_plate_required(self):
        form = InquiryForm(self.data)
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['sequence_number'], [text("field_required")])
