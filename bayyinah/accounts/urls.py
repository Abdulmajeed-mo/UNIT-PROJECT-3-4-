from django.urls import path

from . import views


app_name = "accounts"

urlpatterns = [
    path("sign-up/", views.sign_up_view, name="sign_up_view"),
    path("sign-in/", views.sign_in_view, name="sign_in_view"),

    path("verify-otp/", views.verify_otp_view, name="verify_otp_view"),
    path("resend-otp/", views.resend_otp_view, name="resend_otp_view"),
    path("cancel-otp/", views.cancel_otp_view, name="cancel_otp_view"),

    path("log-out/", views.log_out_view, name="log_out_view"),
    path("profile/", views.profile_view, name="profile_view"),
    path("profile/edit/", views.update_profile_view, name="update_profile_view"),
    path("profile/password/", views.change_password_view, name="change_password_view"),
]