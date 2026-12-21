from django.urls import path

from .views import (
    ChangePasswordView,
    CsrfView,
    EmailChangeRequestView,
    EmailChangeVerifyView,
    LoginView,
    LogoutView,
    MeView,
    ProfilePhotoView,
    RegisterView,
    ResendOTPView,
    VerifyOTPView,
)

urlpatterns = [
    path("csrf/", CsrfView.as_view()),
    path("register/", RegisterView.as_view()),
    path("verify-otp/", VerifyOTPView.as_view()),
    path("resend-otp/", ResendOTPView.as_view()),
    path("login/", LoginView.as_view()),
    path("logout/", LogoutView.as_view()),
    path("me/", MeView.as_view()),
    path("change-password/", ChangePasswordView.as_view()),
    path("email-change/request/", EmailChangeRequestView.as_view()),
    path("email-change/verify/", EmailChangeVerifyView.as_view()),
    path("photo/", ProfilePhotoView.as_view()),
]
