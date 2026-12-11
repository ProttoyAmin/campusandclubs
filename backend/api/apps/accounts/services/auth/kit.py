"""Helpers our DRF views use to drive allauth's own flows.

allauth's headless views are not mounted (we expose our own endpoints), so
the pieces those views do for us live here: rate limits, form errors as DRF
errors, the code checks, the session "flows" list, the Google code exchange,
and turning allauth's reauthentication signal into an API error.
"""
from __future__ import annotations

from contextlib import contextmanager
from types import SimpleNamespace
from typing import Iterator

import requests
from allauth import app_settings as allauth_settings
from allauth.account import app_settings as account_settings
from allauth.account.adapter import get_adapter as get_account_adapter
from allauth.account.internal.flows import password_reset_by_code
from allauth.account.internal.flows.code_verification import AbstractCodeVerificationProcess
from allauth.account.internal.stagekit import LOGIN_SESSION_KEY, get_pending_stage
from allauth.core import ratelimit
from allauth.core.exceptions import ImmediateHttpResponse, RateLimited, ReauthenticationRequired
from allauth.core.internal.cryptokit import compare_user_code
from allauth.headless.constants import Client, Flow
from allauth.headless.socialaccount.inputs import ProviderTokenInput
from allauth.socialaccount.adapter import get_adapter as get_socialaccount_adapter
from allauth.socialaccount.models import SocialLogin
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import HttpRequest
from rest_framework import status
from rest_framework.exceptions import APIException, ErrorDetail, Throttled, ValidationError


class Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "You are already signed in."
    default_code = "conflict"


class ReauthenticationNeeded(APIException):
    """403 with code "reauthentication_required": ask for the password,
    POST it to accounts/reauthenticate/, then retry the action. Not a 401,
    so clients don't mistake it for a signed-out session."""
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "Please confirm your password to continue."
    default_code = "reauthentication_required"


@contextmanager
def sensitive_action() -> Iterator[None]:
    """Wrap an allauth call that may ask for a recent sign-in."""
    try:
        yield
    except ReauthenticationRequired:
        raise ReauthenticationNeeded()
    except ImmediateHttpResponse:
        # allauth answers "go reauthenticate" with a redirect response
        raise ReauthenticationNeeded()



GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"


def exchange_google_code(request: HttpRequest, code: str) -> dict:
    """Swap a Google auth code from the popup (redirect_uri "postmessage")
    for an id_token allauth can verify."""
    app = get_socialaccount_adapter().get_app(request, "google")
    try:
        response = requests.post(
            GOOGLE_TOKEN_URL,
            data={
                "code": code,
                "client_id": app.client_id,
                "client_secret": app.secret,
                "redirect_uri": "postmessage",
                "grant_type": "authorization_code",
            },
            timeout=10,
        )
    except requests.RequestException:
        raise ValidationError({"code": ["Couldn't reach Google. Try again."]})
    id_token = response.json().get("id_token") if response.ok else None
    if not id_token:
        raise ValidationError({"code": ["Invalid code or failed to exchange code for token."]})
    return {"id_token": id_token, "client_id": app.client_id}


def provider_token(request: HttpRequest, data: dict) -> dict:
    """The provider token from a request body: either a ready token dict
    ({"id_token", "client_id"}, the mobile app) or a Google auth code (web)."""
    if data.get("code"):
        return exchange_google_code(request, data["code"])
    return data["token"]


def provider_sociallogin(data: dict, process: str) -> SocialLogin:
    inp = ProviderTokenInput(data={"provider": data["provider"], "process": process, "token": data["token"]})
    if not inp.is_valid():
        raise ValidationError(form_errors(inp))
    return inp.cleaned_data["sociallogin"]


def check_process_code(process: AbstractCodeVerificationProcess, code: str) -> None:
    """Works for any allauth code-verification process (email, password reset)."""
    if process.user is None or not compare_user_code(actual=code, expected=process.code):

        if not process.record_invalid_attempt():
            raise Conflict("Too many incorrect attempts. Request a new code.")
        
        left = process.max_attempts - process.state["failed_attempts"]
        raise ValidationError({"code": [f"Incorrect code. {left} attempt(s) left."]})



def consume_rate_limit(request: HttpRequest, action: str, key: str | None = None, user=None) -> None:
    try:
        ratelimit.consume(request, action=action, key=key, user=user, raise_exception=True)
    except RateLimited:
        raise Throttled(detail="Too many attempts. Try again in a minute.")

def form_errors(form) -> dict:
    out = {}
    for field, errs in form.errors.as_data().items():
        key = "non_field_errors" if field == "__all__" else field
        out[key] = [ErrorDetail(m, code=e.code or "invalid") for e in errs for m in e.messages]
    return out

def django_errors(e: DjangoValidationError) -> list[ErrorDetail]:
    return [ErrorDetail(m, code=err.code or "invalid") for err in e.error_list for m in err.messages]


def _ensure_headless_client(request, client=Client.BROWSER):
    """Headless views set this; our DRF views don't."""
    if not hasattr(request, "allauth"):
        request.allauth = SimpleNamespace()
    if not hasattr(request.allauth, "headless"):
        request.allauth.headless = SimpleNamespace(client=client)


def get_auth_flows(request: HttpRequest) -> list[dict]:
    """Same shape as allauth headless session flows."""
    _ensure_headless_client(request)
    ret: list[dict] = []
    user = request.user

    if user.is_authenticated:
        from allauth.account.internal.flows import reauthentication
        ret.extend(reauthentication.get_reauthentication_flows(user))           #type: ignore
    else:
        if not allauth_settings.SOCIALACCOUNT_ONLY:
            ret.append({"id": Flow.LOGIN})
        if account_settings.LOGIN_BY_CODE_ENABLED:
            ret.append({"id": Flow.LOGIN_BY_CODE})
        if (
            get_account_adapter().is_open_for_signup(request)
            and not allauth_settings.SOCIALACCOUNT_ONLY
        ):
            ret.append({"id": Flow.SIGNUP})
        if allauth_settings.SOCIALACCOUNT_ENABLED:
            from allauth.headless.socialaccount.response import provider_flows
            ret.extend(provider_flows(request))
        if allauth_settings.MFA_ENABLED:
            from allauth.mfa import app_settings as mfa_settings
            if mfa_settings.PASSKEY_LOGIN_ENABLED:
                ret.append({"id": Flow.MFA_LOGIN_WEBAUTHN})

    # pending stage (verify_email, mfa_authenticate, …)
    stage = get_pending_stage(request)
    stage_key = stage.key if stage else None
    if not stage_key:
        lsk = request.session.get(LOGIN_SESSION_KEY)
        if isinstance(lsk, str):
            stage_key = lsk
    if stage_key:
        pending = {"id": stage_key, "is_pending": True}
        # upsert
        existing = next((f for f in ret if f["id"] == stage_key), None)
        if existing:
            existing.update(pending)
        else:
            ret.append(pending)

    if (
        not allauth_settings.SOCIALACCOUNT_ONLY
        and account_settings.PASSWORD_RESET_BY_CODE_ENABLED
    ):
        ret.append(
            {
                "id": Flow.PASSWORD_RESET_BY_CODE,
                "is_pending": bool(
                    password_reset_by_code.PasswordResetVerificationProcess.resume(request)
                ),
            }
        )

    return ret