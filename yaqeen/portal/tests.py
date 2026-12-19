from datetime import timedelta
from urllib.parse import urlsplit

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from registry.models import Citizen, Vehicle, Document

from .models import ApiRequestLog


class PortalTests(TestCase):

    fixtures = ['registry_data']

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(
            username='portal_admin',
            password='TestPassword123!'
        )

        cls.employee = User.objects.create_user(
            username='employee',
            password='TestPassword123!'
        )

    def test_anonymous_access(self):
        for name in ['dashboard_view', 'logs_view', 'records_view']:
            with self.subTest(page=name):
                response = self.client.get(reverse(f'portal:{name}'))

                self.assertEqual(response.status_code, 302)
                self.assertEqual(
                    urlsplit(response.url).path,
                    reverse('portal:login_view')
                )

    def test_regular_user_access_denied(self):
        self.client.force_login(self.employee)

        for name in ['dashboard_view', 'logs_view', 'records_view']:
            with self.subTest(page=name):
                response = self.client.get(reverse(f'portal:{name}'))
                self.assertEqual(response.status_code, 403)

    def test_admin_login(self):
        response = self.client.post(
            reverse('portal:login_view'),
            {
                'username': 'portal_admin',
                'password': 'TestPassword123!'
            }
        )

        self.assertRedirects(
            response,
            reverse('portal:dashboard_view')
        )

        self.assertEqual(
            self.client.session['_auth_user_id'],
            str(self.admin.pk)
        )

    def test_regular_user_login_rejected(self):
        response = self.client.post(
            reverse('portal:login_view'),
            {
                'username': 'employee',
                'password': 'TestPassword123!'
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_invalid_password(self):
        response = self.client.post(
            reverse('portal:login_view'),
            {
                'username': 'portal_admin',
                'password': 'wrong_password'
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_logout(self):
        self.client.force_login(self.admin)

        url = reverse('portal:logout_view')

        self.assertEqual(self.client.get(url).status_code, 405)

        response = self.client.post(url)

        self.assertRedirects(
            response,
            reverse('portal:login_view')
        )

        self.assertNotIn('_auth_user_id', self.client.session)

    def test_dashboard_statistics(self):
        self.client.force_login(self.admin)

        ApiRequestLog.objects.create(
            endpoint='identity/verify/',
            method='POST',
            status_code=200,
            duration_ms=100
        )

        ApiRequestLog.objects.create(
            endpoint='vehicles/lookup/',
            method='POST',
            status_code=404,
            duration_ms=200
        )

        old_log = ApiRequestLog.objects.create(
            endpoint='documents/lookup/',
            method='POST',
            status_code=200,
            duration_ms=300
        )

        ApiRequestLog.objects.filter(pk=old_log.pk).update(
            created_at=timezone.now() - timedelta(days=1)
        )

        response = self.client.get(
            reverse('portal:dashboard_view')
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_requests'], 3)
        self.assertEqual(response.context['today_requests'], 2)
        self.assertEqual(response.context['successful_requests'], 1)
        self.assertEqual(response.context['average_duration'], 150)

        self.assertEqual(
            response.context['citizens_count'],
            Citizen.objects.count()
        )

        self.assertEqual(
            response.context['vehicles_count'],
            Vehicle.objects.count()
        )

        self.assertEqual(
            response.context['documents_count'],
            Document.objects.count()
        )

    def test_logs_search_and_filter(self):
        self.client.force_login(self.admin)

        for endpoint, status in [
            ('identity/verify/', 200),
            ('vehicles/lookup/', 404),
            ('documents/lookup/', 500),
        ]:
            ApiRequestLog.objects.create(
                endpoint=endpoint,
                method='POST',
                status_code=status,
                duration_ms=100
            )

        url = reverse('portal:logs_view')

        response = self.client.get(url, {'q': 'identity'})

        self.assertEqual(len(response.context['logs']), 1)
        self.assertEqual(
            response.context['logs'][0].endpoint,
            'identity/verify/'
        )

        filters = {
            'success': 200,
            'client_error': 404,
            'server_error': 500
        }

        for status, expected_code in filters.items():
            with self.subTest(status=status):
                response = self.client.get(
                    url,
                    {'status': status}
                )

                self.assertEqual(
                    len(response.context['logs']),
                    1
                )

                self.assertEqual(
                    response.context['logs'][0].status_code,
                    expected_code
                )

    def test_logs_pagination(self):
        self.client.force_login(self.admin)

        ApiRequestLog.objects.bulk_create([
            ApiRequestLog(
                endpoint='identity/verify/',
                method='POST',
                status_code=200,
                duration_ms=100
            )
            for _ in range(16)
        ])

        url = reverse('portal:logs_view')

        response = self.client.get(url)

        self.assertEqual(len(response.context['logs']), 15)
        self.assertTrue(response.context['page_obj'].has_next())

        response = self.client.get(url, {'page': 2})

        self.assertEqual(len(response.context['logs']), 1)

    def test_registry_records(self):
        self.client.force_login(self.admin)

        models = {
            'citizens': Citizen,
            'vehicles': Vehicle,
            'documents': Document
        }

        for record_type, model in models.items():
            with self.subTest(record_type=record_type):
                response = self.client.get(
                    reverse('portal:records_view'),
                    {'type': record_type}
                )

                self.assertEqual(response.status_code, 200)

                self.assertEqual(
                    response.context['record_type'],
                    record_type
                )

                self.assertEqual(
                    response.context['page_obj'].paginator.count,
                    model.objects.count()
                )

                self.assertGreater(
                    len(response.context['records']),
                    0
                )

    def test_invalid_record_type(self):
        self.client.force_login(self.admin)

        response = self.client.get(
            reverse('portal:records_view'),
            {'type': 'invalid'}
        )

        self.assertEqual(
            response.context['record_type'],
            'citizens'
        )

    def test_theme_toggle(self):
        self.client.force_login(self.admin)

        url = reverse('portal:toggle_theme_view')

        self.assertEqual(self.client.get(url).status_code, 405)

        self.client.post(url)

        self.assertEqual(
            self.client.session['portal_theme'],
            'dark'
        )

        self.client.post(url)

        self.assertEqual(
            self.client.session['portal_theme'],
            'light'
        )

    def test_unsafe_redirect_rejected(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse('portal:toggle_theme_view'),
            {'next': 'https://example.com'}
        )

        self.assertRedirects(
            response,
            reverse('portal:dashboard_view')
        )

    @override_settings(YAQEEN_API_KEY='test-api-key')
    def test_api_request_logging(self):
        response = self.client.post(
            '/api/v1/identity/verify/',
            data={},
            content_type='application/json',
            HTTP_X_API_KEY='wrong-key'
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(ApiRequestLog.objects.count(), 1)

        log = ApiRequestLog.objects.first()

        self.assertIn('identity/verify', log.endpoint)
        self.assertEqual(log.method, 'POST')
        self.assertEqual(log.status_code, 401)
        self.assertGreaterEqual(log.duration_ms, 0)