"""Rules for the signed-in devices list (UserSession rows)."""
from __future__ import annotations

from typing import Any

from core.policies.base import Policy
from core.policies.decision import Decision

from ..models import User, UserSession


class SessionPolicy(Policy[Any, UserSession]):
    """`actor` is the signed-in user, `record` a UserSession row.
    `current_key` is the session key of the request doing the action."""

    def __init__(self, actor: Any, record: UserSession, current_key: str | None = None) -> None:
        super().__init__(actor, record)
        self.current_key = current_key

    def _owns(self) -> bool:
        return isinstance(self.actor, User) and self.record.user_id == self.actor.pk

    def can_revoke(self) -> Decision:
        if not self._owns():
            return Decision.deny("Session not found.")
        if self.current_key and self.record.session_key == self.current_key:
            return Decision.deny("Sign out to end the session you're using.")
        return Decision.allow()
