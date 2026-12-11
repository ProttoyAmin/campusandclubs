"""Google (and later other providers) connected to the signed-in account.

Connecting runs allauth's "connect" process, which attaches the provider
account to this user (it never signs anyone in) and emails an "account
connected" notice. Disconnecting refuses to leave the account without a way
to sign in, and emails an "account disconnected" notice.
"""
from __future__ import annotations

from allauth.headless.socialaccount.internal import complete_token_login
from allauth.socialaccount.internal.flows import connect as social_connect
from allauth.socialaccount.models import SocialAccount
from allauth.socialaccount.providers.base.constants import AuthProcess
from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.exceptions import NotAuthenticated, ValidationError

from core.services import BaseService

from ...models import User
from ...repositories import UserRepository
from ..auth.kit import consume_rate_limit, provider_sociallogin, provider_token, sensitive_action


class ProviderService(BaseService[User, UserRepository]):
    repository_class = UserRepository

    def list(self) -> list[dict]:
        user = self.require_actor()
        return [
            {"id": a.pk, "provider": a.provider, "uid": a.uid, "display": a.get_provider_account().to_str()}
            for a in SocialAccount.objects.filter(user=user)
        ]

    def connect(self, data: dict) -> list[dict]:
        user = self.require_actor()
        request = self.http_request
        consume_rate_limit(request, "manage_email", user=user)

        token = provider_token(request, data)
        sociallogin = provider_sociallogin({"provider": data["provider"], "token": token}, process=AuthProcess.CONNECT)
        try:
            with sensitive_action():
                complete_token_login(request, sociallogin)
        except DjangoValidationError as e:
            # e.g. "connected_other": this Google account belongs to someone else
            raise ValidationError({"token": e.messages})
        except DjangoPermissionDenied:
            raise NotAuthenticated()
        return self.list()

    def disconnect(self, provider: str, uid: str) -> list[dict]:
        user = self.require_actor()
        request = self.http_request

        account = SocialAccount.objects.filter(user=user, provider=provider, uid=uid).first()
        if account is None:
            raise ValidationError({"account": ["Account not found."]})

        try:
            social_connect.validate_disconnect(request, account)
            with sensitive_action():
                social_connect.disconnect(request, account)
        except DjangoValidationError as e:
            raise ValidationError({"account": e.messages})
        return self.list()
