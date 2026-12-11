"""Authentication endpoints.

The web client uses Django sessions (cookie + CSRF). Every view here drives
allauth's own flows through AuthService and answers with the same AuthState
envelope, so a JWT client can reuse the exact same paths later.
"""
from django.urls import URLPattern, URLResolver, path

from apps.accounts.views.auth import (
    ConfigAPIView,
    ConfirmEmailCodeView,
    ConfirmLoginCodeView,
    LoginView,
    LogoutView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    PasswordResetVerifyView,
    ProviderLoginView,
    ProviderSignupView,
    ReauthenticateView,
    RequestLoginCodeView,
    ResendEmailCodeView,
    ResendLoginCodeView,
    SessionView,
    SignUpView,
    TwoFactorAuthenticateView,
    csrf_token_view,
)

urlpatterns: list[URLPattern | URLResolver] = [
    # Session bootstrap
    path("csrf/", csrf_token_view, name="csrf"),
    path("config/", ConfigAPIView.as_view(), name="config_session"),
    # GET state, DELETE = sign out
    path("session/", SessionView.as_view(), name="session"),
    path("logout/", LogoutView.as_view(), name="logout"),

    # Password sign in
    path("login/", LoginView.as_view(), name="login"),

    # Sign in by emailed code
    path("code/request/", RequestLoginCodeView.as_view(), name="request_login_code"),
    path("code/confirm/", ConfirmLoginCodeView.as_view(), name="confirm_login_code"),
    path("code/resend/", ResendLoginCodeView.as_view(), name="resend_login_code"),

    # Second step when two-factor sign-in is on (pending_stage "mfa_authenticate")
    path("2fa/authenticate/", TwoFactorAuthenticateView.as_view(), name="two_factor_authenticate"),

    # Sign up and the email verification that follows it
    path("signup/", SignUpView.as_view(), name="signup"),
    path("email/verify/", ConfirmEmailCodeView.as_view(), name="email_verify"),
    path("email/verify/resend/", ResendEmailCodeView.as_view(), name="email_verify_resend"),

    # Password reset by code
    path("reset-password/", PasswordResetRequestView.as_view(), name="reset_password"),
    path("reset-password/verify/", PasswordResetVerifyView.as_view(), name="reset_password_verify"),
    path("reset-password/confirm/", PasswordResetConfirmView.as_view(), name="reset_password_confirm"),

    # Confirm the password again before a sensitive change
    path("reauthenticate/", ReauthenticateView.as_view(), name="reauthenticate"),

    # Third-party providers (Google)
    path("provider/login/", ProviderLoginView.as_view(), name="provider_login"),
    path("provider/signup/", ProviderSignupView.as_view(), name="provider_signup"),
]
