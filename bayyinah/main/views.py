from django.shortcuts import render, redirect
from django.http import HttpRequest
from django.utils.http import url_has_allowed_host_and_scheme
from .middleware import LANGUAGE_COOKIE
from .translate import text


def home_view(request: HttpRequest):
    return render(request, "main/home.html")


def team_view(request: HttpRequest):
    members = [
        {
            "name": text("majeed_name"),
            "photo": "images/team/majeed.jpg",
            "linkedin": "https://www.linkedin.com/in/abdulmajeed-mohammed1",
        },
        {
            "name": text("mohammed_name"),
            "photo": "images/team/mohammed.jpg",
            "linkedin": "https://www.linkedin.com/in/mohammed-alnsafi-015b28453",
        },
    ]
    return render(request, "main/team.html", {"members": members})


def toggle_theme_view(request: HttpRequest):
    if request.method == "POST":
        if request.session.get("theme") == "dark":
            request.session["theme"] = "light"
        else:
            request.session["theme"] = "dark"

    next_url = request.POST.get("next", "")
    if url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)
    return redirect("main:home_view")


def toggle_language_view(request: HttpRequest):
    next_url = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        next_url = "main:home_view"

    response = redirect(next_url)
    if request.method == "POST":
        new_lang = "en" if request.lang == "ar" else "ar"
        response.set_cookie(LANGUAGE_COOKIE, new_lang, max_age=60 * 60 * 24 * 365)
    return response
