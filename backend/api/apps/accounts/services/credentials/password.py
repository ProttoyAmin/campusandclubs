"""Changing or setting the signed-in user's password.

allauth's flow does the rest: it emails a "password changed" (or "set")
notice and, with ACCOUNT_LOGOUT_ON_PASSWORD_CHANGE, signs this session out.
Every other session dies with the old password hash and is pruned from the
devices list (see SessionService.prune).
"""
from __future__ import annotations

from allauth.account.adapter import get_adapter as get_account_adapter
from allauth.account.internal.flows import password_change
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.exceptions import ValidationError

from core.services import BaseService

from ...models import User
from ...repositories import UserRepository
from ..auth.kit import consume_rate_limit
from ..auth.state import AuthState, get_auth_state


class PasswordService(BaseService[User, UserRepository]):
    repository_class = UserRepository

    def change(self, current_password: str | None, new_password: str) -> AuthState:
        user = self.require_actor()
        request = self.http_request
        consume_rate_limit(request, "change_password", user=user)

        has_password = user.has_usable_password()
        if has_password and (not current_password or not user.check_password(current_password)):
            raise ValidationError({"current_password": ["Incorrect password."]})

        try:
            get_account_adapter().clean_password(new_password, user=user)
        except DjangoValidationError as e:
            raise ValidationError({"new_password1": e.messages})

        password_change.change_password(user=user, password=new_password)
        if has_password:
            password_change.finalize_password_change(request, user)
        else:
            password_change.finalize_password_set(request, user)
        return get_auth_state(request)
