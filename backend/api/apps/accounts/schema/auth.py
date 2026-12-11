"""OpenAPI docs for accounts/ auth endpoints (sign in, sign up, codes, reset).

Every response is the `{success, message, data}` envelope; `api_response`
names it, and the name becomes the generated TypeScript type.
"""
from drf_spectacular.utils import OpenApiResponse, extend_schema

from core.schema.api_response import api_response

from ..serializers.auth import (
    AuthConfigSerializer,
    AuthStateSerializer,
    CodeResentSerializer,
    ConfirmCodeSerializer,
    EmailVerifiedSerializer,
    LoginCodeSentSerializer,
    LoginInputSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    PasswordResetSentSerializer,
    PendingProviderSignupSerializer,
    ProviderSignupSerializer,
    ReauthenticateSerializer,
    RequestLoginCodeSerializer,
    ResetCodeConfirmedSerializer,
    SignupResponseSerializer,
    SignupSerializer,
    VerifyResetCodeSerializer,
)
from ..serializers.user import ProviderTokenSerializer, TwoFactorCodeSerializer

AUTH = "Authentication"

# The answer of every endpoint that changes who is signed in.
AuthStateResponse = api_response(AuthStateSerializer(), name="AuthStateResponse")

INVALID = OpenApiResponse(description="Validation failed, or a wrong code or password.")
NO_PENDING = OpenApiResponse(description="No pending step (it expired, or already signed in).")
THROTTLED = OpenApiResponse(description="Too many attempts. Wait and try again.")


def _auth_state(operation_id: str, summary: str, *, request=None, description: str = "",
                extra: dict | None = None):
    responses = {200: AuthStateResponse, 400: INVALID, 429: THROTTLED}
    responses.update(extra or {})
    return extend_schema(operation_id=operation_id, summary=summary, description=description,
                         tags=[AUTH], request=request, responses=responses)


# ---- session ------------------------------------------------------------

config_schema = extend_schema(
    operation_id="auth_config",
    summary="Sign-in options",
    description="Login methods, the providers that can sign in or be connected "
                "(Google, with its client id) and the two-factor types.",
    tags=[AUTH],
    responses={200: api_response(AuthConfigSerializer(), name="AuthConfigResponse")},
)

session_schema = _auth_state("auth_session", "Current auth state")
end_session_schema = _auth_state("end_session", "Sign out (DELETE session/)")
logout_schema = _auth_state("logout", "Sign out")

# ---- password sign in -----------------------------------------------------

login_schema = _auth_state(
    "login", "Sign in",
    request=LoginInputSerializer,
    description="Signs in with a username or email and a password. `pending_stage` is set "
                "when another step is needed first: `verify_email`, or `mfa_authenticate` "
                "when two-factor sign-in is on (then POST the code to accounts/2fa/authenticate/).",
    extra={409: NO_PENDING},
)

# ---- sign in by emailed code ----------------------------------------------

request_login_code_schema = extend_schema(
    operation_id="request_login_code",
    summary="Email me a sign-in code",
    tags=[AUTH],
    request=RequestLoginCodeSerializer,
    responses={200: api_response(LoginCodeSentSerializer(), name="LoginCodeSentResponse"),
               400: INVALID, 409: NO_PENDING, 429: THROTTLED},
)
confirm_login_code_schema = _auth_state("confirm_login_code", "Sign in with the emailed code",
                                        request=ConfirmCodeSerializer, extra={409: NO_PENDING})
resend_login_code_schema = extend_schema(
    operation_id="resend_login_code",
    summary="Send the sign-in code again",
    tags=[AUTH],
    request=None,
    responses={200: api_response(CodeResentSerializer(), name="LoginCodeResentResponse"),
               409: NO_PENDING, 429: THROTTLED},
)

# ---- two-factor -------------------------------------------------------------

two_factor_authenticate_schema = _auth_state(
    "two_factor_authenticate", "Enter the two-factor code",
    request=TwoFactorCodeSerializer,
    description="The second sign-in step when `pending_stage` is `mfa_authenticate`. "
                "Takes the 6-digit code from the authenticator app or an unused backup code.",
    extra={409: NO_PENDING},
)

# ---- sign up ------------------------------------------------------------------

register_schema = extend_schema(
    operation_id="register",
    summary="Sign up",
    description="Creates an account and emails a verification code.",
    tags=[AUTH],
    request=SignupSerializer,
    responses={201: api_response(SignupResponseSerializer(), name="RegisterResponse"),
               400: OpenApiResponse(description="Duplicate email or username, weak password..."),
               429: THROTTLED},
)
confirm_signup_email_schema = extend_schema(
    operation_id="confirm_signup_email",
    summary="Verify the email with the code",
    tags=[AUTH],
    request=ConfirmCodeSerializer,
    responses={200: api_response(EmailVerifiedSerializer(), name="EmailVerifiedResponse"),
               400: INVALID, 409: NO_PENDING, 429: THROTTLED},
)
resend_signup_email_schema = extend_schema(
    operation_id="resend_signup_email",
    summary="Send the verification code again",
    tags=[AUTH],
    request=None,
    responses={200: api_response(CodeResentSerializer(), name="SignupCodeResentResponse"),
               409: NO_PENDING, 429: THROTTLED},
)

# ---- password reset ---------------------------------------------------------

request_password_reset_schema = extend_schema(
    operation_id="request_password_reset",
    summary="Email me a reset code",
    tags=[AUTH],
    request=PasswordResetRequestSerializer,
    responses={200: api_response(PasswordResetSentSerializer(), name="PasswordResetSentResponse"),
               400: INVALID, 429: THROTTLED},
)
verify_reset_code_schema = extend_schema(
    operation_id="verify_reset_code",
    summary="Check the reset code",
    tags=[AUTH],
    request=VerifyResetCodeSerializer,
    responses={200: api_response(ResetCodeConfirmedSerializer(), name="ResetCodeConfirmedResponse"),
               400: INVALID, 409: NO_PENDING, 429: THROTTLED},
)
confirm_password_reset_schema = _auth_state("confirm_password_reset", "Set the new password",
                                            request=PasswordResetConfirmSerializer,
                                            extra={409: NO_PENDING})

# ---- reauthenticate ---------------------------------------------------------

reauthenticate_schema = _auth_state(
    "reauthenticate", "Confirm my password",
    request=ReauthenticateSerializer,
    description="Call when an action answers 403 `reauthentication_required`, then retry it. "
                "Counts as a recent sign-in for 5 minutes.",
)

# ---- Google -----------------------------------------------------------------

provider_login_schema = _auth_state(
    "provider_login", "Sign in with Google",
    request=ProviderTokenSerializer,
    description="`pending_signup` is true when the account still needs a username; "
                "then GET and POST accounts/provider/signup/.",
)
pending_provider_signup_schema = extend_schema(
    operation_id="pending_provider_signup",
    summary="The Google sign-up in progress",
    tags=[AUTH],
    responses={200: api_response(PendingProviderSignupSerializer(), name="PendingProviderSignupResponse"),
               409: NO_PENDING},
)
complete_provider_signup_schema = _auth_state("complete_provider_signup", "Finish the Google sign-up",
                                              request=ProviderSignupSerializer, extra={409: NO_PENDING})
