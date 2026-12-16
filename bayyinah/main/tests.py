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

    def test_team_page(self):
        response = self.client.get(reverse("main:team_view"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Abdulmajeed Mohammed")
        self.assertContains(response, "Mohammed Alnsafi")
        self.assertContains(response, "https://www.linkedin.com/in/abdulmajeed-mohammed1")
        self.assertContains(response, "https://www.linkedin.com/in/mohammed-alnsafi-015b28453")

    def test_team_page_in_arabic(self):
        self.client.cookies["lang"] = "ar"
        response = self.client.get(reverse("main:team_view"))
        self.assertContains(response, "عبدالمجيد محمد")
        self.assertContains(response, "محمد النصافي")

    def test_footer_links_to_team(self):
        self.assertContains(self.client.get(reverse("main:home_view")), f'href="{reverse("main:team_view")}"')

    def test_unknown_page(self):
        self.assertEqual(self.client.get("/no-such-page/").status_code, 404)
