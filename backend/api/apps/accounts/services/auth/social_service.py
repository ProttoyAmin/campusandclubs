"""Signing in or up with a provider (Google)."""
from __future__ import annotations

import logging

from allauth.core.exceptions import ImmediateHttpResponse, SignupClosedException
from allauth.headless.socialaccount.internal import complete_token_login
from allauth.socialaccount.adapter import get_adapter as get_socialaccount_adapter
from allauth.socialaccount.forms import SignupForm as SocialSignUpForm
from allauth.socialaccount.internal.flows import signup as social_signup_flow
from allauth.socialaccount.providers.base.constants import AuthProcess
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import HttpRequest
from rest_framework.exceptions import PermissionDenied, ValidationError

from core.services import BaseService

from ...models import User
from ...repositories import UserRepository
from .kit import Conflict, consume_rate_limit, form_errors, provider_sociallogin, provider_token
from .state import AuthState, get_auth_state

logger = logging.getLogger(__name__)


class SocialAccountService(BaseService[User, UserRepository]):
    repository_class = UserRepository

    def login_with_provider(self, request: HttpRequest, data: dict) -> AuthState:
        if request.user.is_authenticated:
            raise Conflict("You are already signed in.")

        consume_rate_limit(request, "login")
        token = provider_token(request, data)
        sociallogin = provider_sociallogin({"provider": data["provider"], "token": token}, process=AuthProcess.LOGIN)

        try:
            complete_token_login(request, sociallogin)
        except DjangoValidationError as e:
            # allauth turns every verification failure into "Invalid token.";
            # log the real reason (clock skew, key fetch, audience, replay...).
            logger.warning("Provider token rejected: %s", _root_cause(e))
            raise ValidationError({"token": e.messages})
        except SignupClosedException:
            raise PermissionDenied("Signups are currently closed.")
        except ImmediateHttpResponse:
            pass

        state = get_auth_state(request)
        if not (state.authenticated or state.pending_stage or state.pending_signup):
            raise PermissionDenied("This account cannot sign in right now.")
        return state

    def get_pending_provider_signup(self, request: HttpRequest) -> dict:
        sociallogin = social_signup_flow.get_pending_signup(request)
        if not sociallogin:
            raise Conflict("No pending social signup.")
        return {
            "provider": sociallogin.account.provider,
            "email": next((e.email for e in sociallogin.email_addresses), None),
        }

    def complete_provider_signup(self, request: HttpRequest, data: dict) -> AuthState:
        consume_rate_limit(request, "signup")
        social = social_signup_flow.get_pending_signup(request)
        if not social:
            raise Conflict("No pending social signup.")
        if not get_socialaccount_adapter().is_open_for_signup(request, social):
            raise PermissionDenied("Sign-ups are currently closed.")

        form = SocialSignUpForm(data=data, sociallogin=social)
        if not form.is_valid():
            raise ValidationError(form_errors(form))

        try:
            social_signup_flow.signup_by_form(request=request, sociallogin=social, form=form)
        except ImmediateHttpResponse:
            pass
        return get_auth_state(request)


def _root_cause(error: BaseException) -> str:
    """The chain of causes behind an exception, innermost last."""
    parts, seen = [], set()
    current: BaseException | None = error
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        parts.append(f"{type(current).__name__}: {current}")
        current = current.__cause__ or current.__context__
    return " <- ".join(parts)
