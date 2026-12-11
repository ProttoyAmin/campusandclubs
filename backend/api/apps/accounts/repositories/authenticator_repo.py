"""allauth's MFA authenticators (authenticator app, recovery codes)."""
from __future__ import annotations

from allauth.mfa.models import Authenticator
from django.db.models import QuerySet

from core.repositories import BaseRepository

from ..models import User


class AuthenticatorRepository(BaseRepository[Authenticator]):
    model = Authenticator

    def for_user(self, user: User) -> QuerySet[Authenticator]:
        return Authenticator.objects.filter(user=user)

    def totp(self, user: User) -> Authenticator | None:
        return self.for_user(user).filter(type=Authenticator.Type.TOTP).first()

    def recovery_codes(self, user: User) -> Authenticator | None:
        return self.for_user(user).filter(type=Authenticator.Type.RECOVERY_CODES).first()
