"""Two-factor sign-in for the signed-in user (allauth.mfa).

    status()                    what is on, how many backup codes are left
    begin_authenticator()       a new secret + QR code to scan
    activate_authenticator()    confirm the first code; turns 2FA on and
                                returns the backup (recovery) codes
    deactivate_authenticator()  turn 2FA off (backup codes go with it)
    recovery_codes()            show the unused backup codes again
    regenerate_recovery_codes() a fresh set; the old ones stop working

Turning things on or off, and showing the codes, needs a recent sign-in
(allauth's reauthentication, ACCOUNT_REAUTHENTICATION_TIMEOUT): the API
answers 403 "reauthentication_required" and the client asks for the password
via accounts/reauthenticate/, then retries.

The sign-in step itself (the code asked after the password) is
AuthService.authenticate_two_factor.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

from allauth.mfa.adapter import get_adapter as get_mfa_adapter
from allauth.mfa.recovery_codes.internal import flows as recovery_flows
from allauth.mfa.totp.forms import ActivateTOTPForm
from allauth.mfa.totp.internal import auth as totp_auth
from allauth.mfa.totp.internal import flows as totp_flows
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.exceptions import NotFound, ValidationError

from core.mixins import PolicyMixin
from core.services import BaseService

from ...models import User
from ...policies import AccountPolicy
from ...repositories import AuthenticatorRepository
from ..auth.kit import Conflict, django_errors, form_errors, sensitive_action

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class TwoFactorStatus:
    enabled: bool
    authenticator_added_at: object | None
    authenticator_last_used_at: object | None
    recovery_codes_left: int
    recovery_codes_total: int


@dataclass(frozen=True)
class AuthenticatorSetup:
    secret: str
    otpauth_url: str
    qr_svg: str | None


@dataclass(frozen=True)
class RecoveryCodes:
    codes: list[str]
    unused_count: int
    total_count: int


class TwoFactorService(PolicyMixin[AccountPolicy, User], BaseService[object, AuthenticatorRepository]):
    repository_class = AuthenticatorRepository
    policy_class = AccountPolicy

    def _me(self) -> User:
        me = self.require_actor()
        self.authorize(self.policy_for(me).can_manage_security())
        return me

    def _codes(self, user: User) -> RecoveryCodes:
        authenticator = self.repository.recovery_codes(user)
        if authenticator is None:
            return RecoveryCodes(codes=[], unused_count=0, total_count=0)
        wrapper = authenticator.wrap()
        unused = wrapper.get_unused_codes()
        return RecoveryCodes(codes=unused, unused_count=len(unused), total_count=len(wrapper.generate_codes()))

    # ---- reading ---------------------------------------------------------

    def status(self) -> TwoFactorStatus:
        me = self._me()
        totp = self.repository.totp(me)
        codes = self.repository.recovery_codes(me)
        left = total = 0
        if codes is not None:
            wrapper = codes.wrap()
            left, total = len(wrapper.get_unused_codes()), len(wrapper.generate_codes())
        return TwoFactorStatus(
            enabled=totp is not None,
            authenticator_added_at=totp.created_at if totp else None,
            authenticator_last_used_at=totp.last_used_at if totp else None,
            recovery_codes_left=left,
            recovery_codes_total=total,
        )

    # ---- authenticator app ---------------------------------------------

    def begin_authenticator(self) -> AuthenticatorSetup:
        """A new secret, kept in the session until activate_authenticator()."""
        me = self._me()
        if self.repository.totp(me) is not None:
            raise Conflict("Two-factor sign-in is already on.")
        adapter = get_mfa_adapter()
        try:
            from allauth.mfa.internal.flows.add import validate_can_add_authenticator
            validate_can_add_authenticator(me)
        except DjangoValidationError as e:
            raise ValidationError({"non_field_errors": django_errors(e)})

        secret = totp_auth.get_totp_secret(regenerate=True)
        url = adapter.build_totp_url(me, secret)
        try:
            svg = adapter.build_totp_svg(url)
        except ImportError:  # the `qrcode` package isn't installed
            logger.warning("qrcode is not installed; returning the secret without a QR code")
            svg = None
        return AuthenticatorSetup(secret=secret, otpauth_url=url, qr_svg=svg)

    def activate_authenticator(self, code: str) -> RecoveryCodes:
        """Check the first code from the app; turns 2FA on and returns the
        backup codes to save."""
        me = self._me()
        if self.repository.totp(me) is not None:
            raise Conflict("Two-factor sign-in is already on.")
        form = ActivateTOTPForm(data={"code": code}, user=me)
        if not form.is_valid():
            raise ValidationError(form_errors(form))
        with sensitive_action():
            totp_flows.activate_totp(self.http_request, form)
        return self._codes(me)

    def deactivate_authenticator(self) -> TwoFactorStatus:
        me = self._me()
        authenticator = self.repository.totp(me)
        if authenticator is None:
            raise NotFound("Two-factor sign-in is not on.")
        with sensitive_action():
            totp_flows.deactivate_totp(self.http_request, authenticator)
        return self.status()

    # ---- backup codes --------------------------------------------------

    def recovery_codes(self) -> RecoveryCodes:
        me = self._me()
        with sensitive_action():
            wrapper, can_view = recovery_flows.view_recovery_codes(self.http_request)
        if wrapper is None:
            raise NotFound("Turn on two-factor sign-in first.")
        return self._codes(me)

    def regenerate_recovery_codes(self) -> RecoveryCodes:
        me = self._me()
        if not recovery_flows.can_generate_recovery_codes(me):
            raise ValidationError({"non_field_errors": ["Turn on two-factor sign-in first."]})
        with sensitive_action():
            authenticator = recovery_flows.generate_recovery_codes(self.http_request)
        authenticator.wrap().mark_as_viewed()
        return self._codes(me)
