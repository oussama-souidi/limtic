from django.urls import path

from .gestion import PasswordResetConfirmView, PasswordResetRequestView
from .views import (
    CsrfView,
    LoginView,
    LogoutView,
    MeView,
    PasswordChangeView,
    TotpDisableView,
    TotpEnableView,
    TotpSetupView,
)

urlpatterns = [
    path("csrf/", CsrfView.as_view(), name="csrf"),
    path("login/", LoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("me/", MeView.as_view(), name="me"),
    path("mot-de-passe/", PasswordChangeView.as_view(), name="password-change"),
    path("2fa/configurer/", TotpSetupView.as_view(), name="2fa-setup"),
    path("2fa/activer/", TotpEnableView.as_view(), name="2fa-enable"),
    path("2fa/desactiver/", TotpDisableView.as_view(), name="2fa-disable"),
    path("password-reset/", PasswordResetRequestView.as_view(), name="password-reset"),
    path("password-reset/confirm/", PasswordResetConfirmView.as_view(),
         name="password-reset-confirm"),
]
