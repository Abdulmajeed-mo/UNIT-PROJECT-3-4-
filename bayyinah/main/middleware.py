from django.utils import translation


LANGUAGE_COOKIE = "lang"
LANGUAGES = ("en", "ar")


class LanguageMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        lang = request.COOKIES.get(LANGUAGE_COOKIE, "en")
        if lang not in LANGUAGES:
            lang = "en"
        request.lang = lang
        translation.activate(lang)
        return self.get_response(request)
