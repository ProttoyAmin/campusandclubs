"""A notification belongs to exactly one person: its recipient.

Lists never need this (the repository filters by recipient); single-item
routes check it so another user's id answers 404/403, never their data.
"""
from __future__ import annotations

from typing import Any

from apps.notifications.models import Notification
from core.policies.base import Policy
from core.policies.decision import Decision


class NotificationPolicy(Policy[Any, Notification]):
    def _is_recipient(self) -> bool:
        actor = self.actor
        return bool(actor and getattr(actor, "is_authenticated", False) and self.record.recipient_id == actor.pk)

    def can_view(self) -> Decision:
        return Decision.allow() if self._is_recipient() else Decision.deny("This notification isn't yours.")

    def can_update(self) -> Decision:
        return self.can_view()

    def can_delete(self) -> Decision:
        return self.can_view()
