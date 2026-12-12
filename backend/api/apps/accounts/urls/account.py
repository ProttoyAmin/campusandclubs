"""The signed-in user's own account (``me/``) and its credentials."""
from django.urls import URLPattern, URLResolver, path

from apps.accounts.views.account import (
    AccountLifecycleViewSet,
    AvatarViewSet,
    BlockedProfilesViewSet,
    ChangePasswordView,
    ConfirmEmailView,
    EmailAddressesView,
    MeView,
    MyAffiliationsView,
    MyClubsView,
    PreferenceViewSet,
    PrivacySettingsViewSet,
    ProvidersView,
    ResendEmailCodeView,
    RevokeOtherSessionsView,
    SessionsView,
    TwoFactorViewSet,
)

two_factor = TwoFactorViewSet.as_view

urlpatterns: list[URLPattern | URLResolver] = [
    # Profile and preferences
    path("me/", MeView.as_view(), name="me"),
    path("me/avatar/", AvatarViewSet.as_view({"post": "upload", "delete": "remove"}), name="me_avatar"),
    path("me/preference/", PreferenceViewSet.as_view({"get": "retrieve", "patch": "partial_update"}),
         name="me_preference"),

    # Privacy: private profile, online status, messages, blocked profiles
    path("me/privacy/", PrivacySettingsViewSet.as_view({"get": "retrieve", "patch": "partial_update"}),
         name="me_privacy"),
    path("me/privacy/blocked/", BlockedProfilesViewSet.as_view({"get": "list_blocked"}), name="me_blocked_profiles"),
    path("me/privacy/blocked/<uuid:user_id>/", BlockedProfilesViewSet.as_view({"delete": "destroy"}),
         name="me_unblock_profile"),

    # Credentials
    path("change-password/", ChangePasswordView.as_view(), name="change_password"),
    path("me/emails/", EmailAddressesView.as_view(), name="my_emails"),
    path("me/emails/resend/", ResendEmailCodeView.as_view(), name="resend_email_code"),
    path("me/emails/confirm/", ConfirmEmailView.as_view(), name="confirm_email_code"),
    path("provider/manage/", ProvidersView.as_view(), name="manage_providers"),

    # Two-factor sign-in (authenticator app + backup codes)
    path("me/2fa/", two_factor({"get": "status"}), name="me_2fa"),
    path("me/2fa/authenticator/", two_factor({"get": "begin_authenticator", "post": "activate_authenticator",
                                              "delete": "deactivate_authenticator"}),
         name="me_2fa_authenticator"),
    path("me/2fa/recovery-codes/", two_factor({"get": "recovery_codes", "post": "regenerate_recovery_codes"}),
         name="me_2fa_recovery_codes"),

    # Sessions and devices
    path("me/sessions/", SessionsView.as_view(), name="me_session_list_and_revoke"),
    path("me/sessions/revoke-others/", RevokeOtherSessionsView.as_view(), name="me_revoke_other_sessions"),

    # Disable or delete the account
    path("me/deactivate/", AccountLifecycleViewSet.as_view({"post": "deactivate"}), name="me_deactivate"),
    path("me/delete/", AccountLifecycleViewSet.as_view({"post": "delete_account"}), name="me_delete"),

    # Things the user belongs to
    path("me/clubs/", MyClubsView.as_view(), name="my_clubs"),
    path("me/affiliations/", MyAffiliationsView.as_view(), name="my_affiliations"),
]
