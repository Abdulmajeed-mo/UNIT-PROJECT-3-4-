from .translate import TEXTS


def language(request):
    lang = getattr(request, "lang", "en")
    return {
        "lang": lang,
        "dir": "rtl" if lang == "ar" else "ltr",
        "t": TEXTS[lang],
    }
