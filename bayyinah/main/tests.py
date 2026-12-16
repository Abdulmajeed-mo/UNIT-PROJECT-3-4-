from django.test import TestCase
from django.urls import reverse


class HomeTests(TestCase):

    def test_home_in_english(self):
        response = self.client.get(reverse("main:home_view"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'dir="ltr"')
        self.assertContains(response, "BAYYINAH is a safe future.")

    def test_switch_to_arabic(self):
        response = self.client.post(reverse("main:toggle_language_view"), {"next": "/"})
        self.assertRedirects(response, "/")
        self.assertEqual(response.cookies["lang"].value, "ar")
        page = self.client.get(reverse("main:home_view"))
        self.assertContains(page, 'dir="rtl"')
        self.assertContains(page, "بيّنة هو المستقبل الآمن.")

    def test_switch_to_dark_mode(self):
        self.client.post(reverse("main:toggle_theme_view"), {"next": "/"})
        self.assertContains(self.client.get(reverse("main:home_view")), 'data-bs-theme="dark"')

    def test_unsafe_next_is_ignored(self):
        response = self.client.post(reverse("main:toggle_language_view"), {"next": "https://evil.example/"})
        self.assertRedirects(response, reverse("main:home_view"), fetch_redirect_response=False)

    def test_unknown_page(self):
        self.assertEqual(self.client.get("/no-such-page/").status_code, 404)
