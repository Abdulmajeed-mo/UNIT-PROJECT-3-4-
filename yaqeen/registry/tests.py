from django.conf import settings
from django.test import TestCase
from django.urls import reverse


class RegistryAPITests(TestCase):
    fixtures = ['registry_data.json']

    def setUp(self):
        self.headers = {
            'HTTP_X_API_KEY': settings.YAQEEN_API_KEY
        }

        self.identity = {
            'national_id': '1000000001',
            'date_of_birth': '1998-05-15'
        }

    # دالة مشتركة لإرسال طلبات الاختبار
    def post_request(self, endpoint, data):
        return self.client.post(
            reverse(f'registry:{endpoint}'),
            data=data,
            content_type='application/json',
            **self.headers
        )

    # اختبار حالة الخدمة
    def test_health(self):
        response = self.client.get(
            reverse('registry:health_view')
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'ok')

    # اختبار التحقق من الهوية
    def test_identity_verification(self):
        response = self.post_request(
            'verify_identity_view', self.identity
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['match'])

    # اختبار ظهور الاسم الكامل
    def test_full_name(self):
        response = self.post_request(
            'verify_identity_view', self.identity
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['data']['full_name'], 'أحمد التجريبي')

    # اختبار التحقق من المركبة
    def test_vehicle_verification(self):
        response = self.post_request(
            'lookup_vehicle_view',
            {
                **self.identity,
                'sequence_number': '100000001'
            }
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['match'])

    # اختبار التحقق من الوثيقة
    def test_document_verification(self):
        response = self.post_request(
            'lookup_document_view',
            {
                'document_number': 'DOC-0001',
                'document_type': 'driving_license',
                'holder_national_id': '1000000001'
            }
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['match'])

    # اختبار مفتاح API خاطئ
    def test_invalid_api_key(self):
        self.headers['HTTP_X_API_KEY'] = 'invalid-key'

        response = self.post_request(
            'verify_identity_view', self.identity
        )
        self.assertEqual(response.status_code, 401)

    # اختبار طلب بدون مفتاح API
    def test_missing_api_key(self):
        self.headers = {}

        response = self.post_request(
            'verify_identity_view', self.identity
        )
        self.assertEqual(response.status_code, 401)

    # اختبار رقم هوية غير صحيح
    def test_invalid_national_id(self):
        response = self.post_request(
            'verify_identity_view',
            {
                **self.identity,
                'national_id': '123'
            }
        )
        self.assertEqual(response.status_code, 400)

    # اختبار JSON غير صالح
    def test_invalid_json(self):
        response = self.post_request(
            'verify_identity_view', '{invalid}'
        )
        self.assertEqual(response.status_code, 400)

    # اختبار بنية JSON غير صحيحة
    def test_invalid_json_structure(self):
        response = self.post_request(
            'verify_identity_view', []
        )
        self.assertEqual(response.status_code, 400)

    # اختبار هوية غير موجودة
    def test_identity_not_found(self):
        response = self.post_request(
            'verify_identity_view',
            {
                **self.identity,
                'national_id': '1000000099'
            }
        )
        self.assertEqual(response.status_code, 404)

    # اختبار عدم تطابق تاريخ الميلاد
    def test_birth_date_mismatch(self):
        response = self.post_request(
            'verify_identity_view',
            {
                **self.identity,
                'date_of_birth': '2000-01-01'
            }
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()['match'])
        self.assertEqual(response.json()['data'], {})

    # اختبار عدم تطابق ملكية المركبة
    def test_vehicle_ownership_mismatch(self):
        response = self.post_request(
            'lookup_vehicle_view',
            {
                **self.identity,
                'sequence_number': '100000002'
            }
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()['match'])
        self.assertEqual(response.json()['data'], {})

    # اختبار رقم لوحة غير صحيح
    def test_invalid_plate_number(self):
        response = self.post_request(
            'lookup_vehicle_view',
            {
                **self.identity,
                'plate_number': 'ABCD',
                'plate_letters': 'ابد'
            }
        )
        self.assertEqual(response.status_code, 400)

    # اختبار استخدام طريقتي البحث عن المركبة معًا
    def test_multiple_vehicle_lookup_methods(self):
        response = self.post_request(
            'lookup_vehicle_view',
            {
                **self.identity,
                'sequence_number': '100000001',
                'plate_number': '1234',
                'plate_letters': 'ابد'
            }
        )
        self.assertEqual(response.status_code, 400)
