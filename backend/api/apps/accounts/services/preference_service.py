"""The signed-in user's general preferences (search visibility, default post
audience). Privacy settings (private profile, online status, messages, read
receipts, blocks) are in privacy_service."""
from __future__ import annotations

from typing import Any

from core.mixins import PolicyMixin
from core.services import BaseService

from ..models import User, UserPreference
from ..policies import UserPolicy
from ..repositories import UserPreferenceRepository

# What the preferences page may change.
EDITABLE_FIELDS = ("show_in_search", "default_post_visibility")


class PreferenceService(PolicyMixin[UserPolicy, User], BaseService[UserPreference, UserPreferenceRepository]):
    repository_class = UserPreferenceRepository
    policy_class = UserPolicy

    def _me(self) -> User:
        me = self.require_actor()
        self.authorize(self.policy_for(me).can_edit_profile())
        return me

    def get(self) -> UserPreference:
        return self.repository.for_user(self._me())

    def update(self, changes: dict[str, Any]) -> UserPreference:
        fields = {k: v for k, v in changes.items() if k in EDITABLE_FIELDS}
        return self.repository.set(self._me(), **fields)
