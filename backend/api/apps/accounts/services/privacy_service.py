"""The signed-in user's privacy settings: private profile, online status,
who may message them, read receipts, and the profiles they blocked."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from django.db import transaction
from django.db.models import QuerySet
from rest_framework.exceptions import NotFound

from core.mixins import PolicyMixin
from core.services import BaseService

from ..models import User, UserPreference
from ..policies import UserPolicy
from ..repositories import BlockedProfileRepository, UserPreferenceRepository, UserRepository

# Fields that live on the preference row (everything else is on User).
_PREFERENCE_FIELDS = ("show_active_status", "message_request_choice", "read_receipts")


@dataclass(frozen=True)
class PrivacySettings:
    is_private: bool
    show_active_status: bool
    message_request_choice: str
    read_receipts: bool


class PrivacyService(PolicyMixin[UserPolicy, User], BaseService[UserPreference, UserPreferenceRepository]):
    repository_class = UserPreferenceRepository
    policy_class = UserPolicy

    def __init__(self, actor: Any = None, repository: Any = None) -> None:
        super().__init__(actor, repository)
        self.users = UserRepository()
        self.blocks = BlockedProfileRepository()

    def _me(self) -> User:
        me = self.require_actor()
        self.authorize(self.policy_for(me).can_edit_profile())
        return me

    def _settings(self, user: User, preference: UserPreference) -> PrivacySettings:
        return PrivacySettings(
            is_private=user.is_private,
            show_active_status=preference.show_active_status,
            message_request_choice=preference.message_request_choice,
            read_receipts=preference.read_receipts,
        )

    # ---- settings ------------------------------------------------------

    def get(self) -> PrivacySettings:
        me = self._me()
        return self._settings(me, self.repository.for_user(me))

    @transaction.atomic
    def update(self, changes: dict[str, Any]) -> PrivacySettings:
        """Any subset of the PrivacySettings fields. Read receipts work both
        ways: off hides yours from others and theirs from you."""
        me = self._me()
        if "is_private" in changes and changes["is_private"] != me.is_private:
            self.users.update_profile(me, is_private=changes["is_private"])
        preference_changes = {k: v for k, v in changes.items() if k in _PREFERENCE_FIELDS}
        preference = self.repository.set(me, **preference_changes)
        return self._settings(me, preference)

    # ---- blocked profiles ------------------------------------------------

    def blocked(self) -> QuerySet:
        return self.blocks.blocked_by(self._me())

    def unblock(self, user_id: Any) -> QuerySet:
        me = self._me()
        if not self.blocks.unblock(me, user_id):
            raise NotFound("You haven't blocked this profile.")
        return self.blocks.blocked_by(me)
