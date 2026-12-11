"""Deactivating (temporarily disabling) and deleting the signed-in account.

Both ask the user to prove it's them: the password when the account has one,
otherwise (Google-only accounts) a recent sign-in, which allauth tracks for
ACCOUNT_REAUTHENTICATION_TIMEOUT seconds. Both end every session.

Deactivated accounts are hidden from everyone (UserRepository.active,
UserPolicy.can_view_profile) and come back on the next sign-in
(`reactivate`, called from the user_logged_in signal).
"""
from __future__ import annotations

from allauth.account.adapter import get_adapter as get_account_adapter
from allauth.account.internal.flows.reauthentication import did_recently_authenticate
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from core.mixins import PolicyMixin
from core.services import BaseService

from ..models import User
from ..policies import AccountPolicy
from ..repositories import UserRepository
from .auth.kit import ReauthenticationNeeded, consume_rate_limit
from .auth.state import AuthState, get_auth_state
from .security.sessions import SessionService


class AccountLifecycleService(PolicyMixin[AccountPolicy, User], BaseService[User, UserRepository]):
    repository_class = UserRepository
    policy_class = AccountPolicy

    def _confirm_identity(self, user: User, password: str | None) -> None:
        request = self.http_request
        consume_rate_limit(request, "reauthenticate", user=user)
        if user.has_usable_password():
            if not password or not user.check_password(password):
                raise ValidationError({"password": ["Incorrect password."]})
        elif not did_recently_authenticate(request):
            raise ReauthenticationNeeded()

    def _sign_out_everywhere(self, user: User) -> None:
        sessions = SessionService(actor=user)
        sessions.request = self.request
        for row in sessions.repository.for_user(user):
            sessions._end(row)
        get_account_adapter(self.http_request).logout(self.http_request)

    # ---- deactivate ----------------------------------------------------

    def deactivate(self, password: str | None) -> AuthState:
        user = self.require_actor()
        self.authorize(self.policy_for(user).can_deactivate())
        self._confirm_identity(user, password)

        with transaction.atomic():
            self.repository.update_profile(user, deactivated_at=timezone.now())
        get_account_adapter(self.http_request).send_notification_mail("account/email/account_deactivated", user)
        self._sign_out_everywhere(user)
        return get_auth_state(self.http_request)

    @classmethod
    def reactivate(cls, user: User) -> bool:
        """Signing in again turns a deactivated account back on."""
        if user.deactivated_at is None:
            return False
        UserRepository().update_profile(user, deactivated_at=None)
        return True

    # ---- delete ----------------------------------------------------------

    def delete(self, password: str | None, confirm: str) -> AuthState:
        """Permanent. `confirm` must be the username, typed by the user."""
        user = self.require_actor()
        owned = self.repository.owned_club_names(user)
        self.authorize(self.policy_for(user).can_delete(owned))
        if (confirm or "").strip().lower() != user.username.lower():
            raise ValidationError({"confirm": ["Type your username to confirm."]})
        self._confirm_identity(user, password)

        self._sign_out_everywhere(user)
        with transaction.atomic():
            self.repository.delete_account(user)
        return get_auth_state(self.http_request)
