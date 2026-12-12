"""Who may follow, block or list whose connections.

`actor` is the signed-in user, `record` is the other person.
"""
from __future__ import annotations

from apps.accounts.models import User
from apps.accounts.policies import UserPolicy
from core.policies.base import Policy
from core.policies.decision import Decision

from ..repositories import BlockRepository


class ConnectionPolicy(Policy[User, User]):

    def _is_self(self) -> bool:
        return self.actor.pk == self.record.pk

    def _available(self) -> bool:
        return self.record.is_active and self.record.deactivated_at is None

    def can_follow(self) -> Decision:
        if self._is_self():
            return Decision.deny("You can't follow yourself.")
        if not self._available():
            return Decision.deny("This account isn't available.")
        if BlockRepository().either_way(self.actor, self.record):
            return Decision.deny("You can't follow this account.")
        return Decision.allow()

    def can_block(self) -> Decision:
        if self._is_self():
            return Decision.deny("You can't block yourself.")
        return Decision.allow()

    def can_view_connections(self) -> Decision:
        """Followers/following lists: same rule as seeing the profile."""
        return UserPolicy(self.actor, self.record).can_view_profile()
