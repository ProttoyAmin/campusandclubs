"""OpenAPI docs for the signed-in user's own account (accounts/me/...).

Enveloped answers ({success, message, data}) are named with `api_response`;
the name becomes the generated TypeScript type. `me/`, `me/clubs/` and
`me/affiliations/` still answer bare (the web client reads them that way).
"""
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema

from apps.institutes.serializers.affiliates.affiliates_serializer import InstituteAffiliateForUserSerializer
from core.schema.api_response import api_response

from ..serializers.user import (
    AuthenticatorSetupSerializer,
    AvatarUploadSerializer,
    BlockedProfileSerializer,
    ChangePasswordSerializer,
    ConfirmCodeSerializer,
    ConnectedProviderSerializer,
    DeactivateAccountSerializer,
    DeleteAccountSerializer,
    EmailCodeSentSerializer,
    EmailConfirmedSerializer,
    EmailSerializerInput,
    PrivacySettingsSerializer,
    ProviderTokenSerializer,
    RecoveryCodesSerializer,
    TwoFactorCodeSerializer,
    TwoFactorStatusSerializer,
    UserClubMembershipSerializer,
    UserEmailSerializer,
    UserPreferencesSerializer,
    UserProfileSerializer,
    UserSessionsSerializer,
    UserUpdateSerializer,
)
from .auth import AuthStateResponse

ME = "Account"
EMAILS = "Account · Emails"
SECURITY = "Account · Security"
PRIVACY = "Account · Privacy"
DEVICES = "Account · Sessions"

INVALID = OpenApiResponse(description="Validation failed.")
REAUTH = OpenApiResponse(description='`reauthentication_required`: POST the password to '
                                     'accounts/reauthenticate/, then retry.')
THROTTLED = OpenApiResponse(description="Too many attempts. Wait and try again.")
CONFLICT = OpenApiResponse(description="Not possible in the current state (see `detail`).")

EmailListResponse = api_response(UserEmailSerializer(), name="EmailListResponse", many=True)
ConnectedProvidersResponse = api_response(ConnectedProviderSerializer(), name="ConnectedProvidersResponse", many=True)
SessionListResponse = api_response(UserSessionsSerializer(), name="SessionListResponse", many=True)
TwoFactorStatusResponse = api_response(TwoFactorStatusSerializer(), name="TwoFactorStatusResponse")
RecoveryCodesResponse = api_response(RecoveryCodesSerializer(), name="RecoveryCodesResponse")
PrivacySettingsResponse = api_response(PrivacySettingsSerializer(), name="PrivacySettingsResponse")
BlockedProfilesResponse = api_response(BlockedProfileSerializer(), name="BlockedProfilesResponse", many=True)
PreferencesResponse = api_response(UserPreferencesSerializer(), name="PreferencesResponse")
AvatarResponse = api_response(UserProfileSerializer(), name="AvatarResponse")


def _op(operation_id: str, summary: str, tag: str, response, *, request=None, description: str = "",
        parameters=None, errors: dict | None = None):
    return extend_schema(operation_id=operation_id, summary=summary, description=description, tags=[tag],
                         request=request, parameters=parameters, responses={200: response, **(errors or {})})


# ---- profile ----------------------------------------------------------------

me_schema = _op("get_me", "Get my profile", ME, UserProfileSerializer)
update_me_schema = _op("update_me", "Update my profile", ME, UserProfileSerializer,
                       request=UserUpdateSerializer, errors={400: INVALID},
                       description="Any of name, bio, gender, location, website, date_of_birth.")
upload_avatar_schema = _op("upload_avatar", "Change my profile photo", ME, AvatarResponse,
                          request={"multipart/form-data": AvatarUploadSerializer}, errors={400: INVALID},
                          description="Stores the image through the media service and returns my profile.")
remove_avatar_schema = _op("remove_avatar", "Remove my profile photo", ME, AvatarResponse,
                          description="Hides the current photo; earlier uploads are kept.")
my_clubs_schema = _op("get_my_clubs", "List my clubs", ME, UserClubMembershipSerializer(many=True))
my_affiliations_schema = _op("get_my_affiliations", "List my institute affiliations", ME,
                             InstituteAffiliateForUserSerializer(many=True))

# ---- emails -------------------------------------------------------------------

list_emails_schema = _op("list_my_emails", "List my email addresses", EMAILS, EmailListResponse)
add_email_schema = _op("add_email", "Add an email address", EMAILS, EmailListResponse,
                       request=EmailSerializerInput, errors={400: INVALID, 403: REAUTH, 429: THROTTLED},
                       description="Sends a verification code to the new address.")
make_primary_email_schema = _op("make_primary_email", "Make an address primary", EMAILS, EmailListResponse,
                                request=EmailSerializerInput, errors={400: INVALID, 403: REAUTH})
remove_email_schema = _op("remove_email", "Remove an email address", EMAILS, EmailListResponse,
                          request=EmailSerializerInput, errors={400: INVALID, 403: REAUTH})
confirm_email_schema = _op("confirm_email", "Verify an added address", EMAILS,
                           api_response(EmailConfirmedSerializer(), name="EmailConfirmedResponse"),
                           request=ConfirmCodeSerializer, errors={400: INVALID, 409: CONFLICT, 429: THROTTLED})
resend_email_code_schema = _op("resend_email_code", "Send the address's code again", EMAILS,
                               api_response(EmailCodeSentSerializer(), name="EmailCodeSentResponse"),
                               request=EmailSerializerInput, errors={400: INVALID, 409: CONFLICT, 429: THROTTLED})

# ---- password, Google ---------------------------------------------------------

change_password_schema = _op("change_password", "Change or set my password", SECURITY, AuthStateResponse,
                             request=ChangePasswordSerializer, errors={400: INVALID},
                             description="`current_password` is only needed when the account has one. "
                                         "Other devices are signed out.")
list_providers_schema = _op("list_connected_providers", "List connected accounts (Google)", SECURITY,
                            ConnectedProvidersResponse)
connect_provider_schema = _op("connect_provider", "Connect a Google account", SECURITY, ConnectedProvidersResponse,
                              request=ProviderTokenSerializer, errors={400: INVALID, 403: REAUTH})
disconnect_provider_schema = _op(
    "disconnect_provider", "Disconnect a Google account", SECURITY, ConnectedProvidersResponse,
    parameters=[
        OpenApiParameter("provider", OpenApiTypes.STR, OpenApiParameter.QUERY, required=True),
        OpenApiParameter("account", OpenApiTypes.STR, OpenApiParameter.QUERY, required=True,
                         description="The connected account's `uid`."),
    ],
    errors={400: OpenApiResponse(description="It's the only way to sign in: set a password first."),
            403: REAUTH},
)

# ---- two-factor ---------------------------------------------------------------

two_factor_status_schema = _op("two_factor_status", "Two-factor status", SECURITY, TwoFactorStatusResponse)
begin_authenticator_schema = _op(
    "begin_authenticator", "Start authenticator setup", SECURITY,
    api_response(AuthenticatorSetupSerializer(), name="AuthenticatorSetupResponse"),
    errors={403: REAUTH, 409: CONFLICT},
    description="A new secret and its QR code. Scan it, then POST a code from the app to turn two-factor on.",
)
activate_authenticator_schema = _op(
    "activate_authenticator", "Turn on two-factor sign-in", SECURITY, RecoveryCodesResponse,
    request=TwoFactorCodeSerializer, errors={400: INVALID, 403: REAUTH, 409: CONFLICT},
    description="Answers with the backup codes; show them once with a save button.",
)
deactivate_authenticator_schema = _op("deactivate_authenticator", "Turn off two-factor sign-in", SECURITY,
                                      TwoFactorStatusResponse, errors={403: REAUTH, 409: CONFLICT})
get_recovery_codes_schema = _op("get_recovery_codes", "Show my backup codes", SECURITY, RecoveryCodesResponse,
                                errors={403: REAUTH, 409: CONFLICT})
regenerate_recovery_codes_schema = _op("regenerate_recovery_codes", "Create new backup codes", SECURITY,
                                       RecoveryCodesResponse, errors={403: REAUTH, 409: CONFLICT},
                                       description="The old codes stop working.")

# ---- sessions -----------------------------------------------------------------

list_sessions_schema = _op("list_sessions", "List my signed-in devices", DEVICES, SessionListResponse)
revoke_session_schema = _op(
    "revoke_session", "Sign a device out", DEVICES, SessionListResponse,
    parameters=[OpenApiParameter("id", OpenApiTypes.INT, OpenApiParameter.QUERY, required=True)],
    errors={404: OpenApiResponse(description="No such session.")},
)
revoke_other_sessions_schema = _op("revoke_other_sessions", "Sign out every other device", DEVICES,
                                   SessionListResponse, request=None)

# ---- privacy and preferences ---------------------------------------------------

get_privacy_schema = _op("get_privacy", "Get my privacy settings", PRIVACY, PrivacySettingsResponse)
update_privacy_schema = _op("update_privacy", "Update my privacy settings", PRIVACY, PrivacySettingsResponse,
                            request=PrivacySettingsSerializer, errors={400: INVALID},
                            description="Any of is_private, show_active_status, message_request_choice, "
                                        "read_receipts.")
blocked_profiles_schema = _op("list_blocked_profiles", "List profiles I blocked", PRIVACY, BlockedProfilesResponse)
unblock_profile_schema = _op("unblock_profile", "Unblock a profile", PRIVACY, BlockedProfilesResponse,
                             errors={404: OpenApiResponse(description="Not blocked.")})
get_preferences_schema = _op("get_preferences", "Get my preferences", ME, PreferencesResponse)
update_preferences_schema = _op("update_preferences", "Update my preferences", ME, PreferencesResponse,
                                request=UserPreferencesSerializer, errors={400: INVALID},
                                description="Any of show_in_search, default_post_visibility.")

# ---- disable / delete -----------------------------------------------------------

deactivate_account_schema = _op(
    "deactivate_account", "Disable my account", SECURITY, AuthStateResponse,
    request=DeactivateAccountSerializer, errors={400: INVALID, 403: REAUTH, 429: THROTTLED},
    description="Hides the profile and signs out everywhere. Signing in again turns it back on.",
)
delete_account_schema = _op(
    "delete_account", "Delete my account", SECURITY, AuthStateResponse,
    request=DeleteAccountSerializer,
    errors={400: INVALID, 403: OpenApiResponse(description="Still owns clubs, or `reauthentication_required`."),
            429: THROTTLED},
    description="Permanent. `confirm` is the username. Clubs you own must be transferred or deleted first.",
)
