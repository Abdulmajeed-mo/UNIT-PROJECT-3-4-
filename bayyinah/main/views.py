from django.shortcuts import render, redirect
from django.http import HttpRequest
from django.utils.http import url_has_allowed_host_and_scheme


def home_view(request: HttpRequest):
    return render(request, "main/home.html")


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
