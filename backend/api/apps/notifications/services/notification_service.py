"""
Use cases for the signed-in user's own notifications.

REST views and the realtime socket handler both call this class, so a
state change behaves the same whichever way it arrives, and every change
is pushed to the user's other tabs by the publisher.
"""
from __future__ import annotations

import uuid
from typing import Any, Iterable

from django.db.models import QuerySet
from rest_framework.exceptions import NotFound

from apps.notifications.models import Notification
from apps.notifications.policies import NotificationPolicy
from apps.notifications.realtime import publisher
from apps.notifications.repositories import NotificationRepository
from core.services import BaseService


def _uuid(value: Any) -> uuid.UUID | None:
    try:
        return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))
    except (TypeError, ValueError):
        return None


class NotificationService(BaseService[Notification, NotificationRepository]):
    repository_class = NotificationRepository

    # ---- reads ---------------------------------------------------------

    def list(self, *, verb: str | None = None, unread: bool | None = None) -> QuerySet[Notification]:
        return self.repository.for_recipient(self.require_actor(), verb=verb, unread=unread)

    def follow_requests(self) -> QuerySet[Notification]:
        from apps.notifications.models.enums import NotificationVerb

        return self.list(verb=NotificationVerb.FOLLOW_REQUEST)

    def counts(self) -> dict[str, int]:
        return self.repository.counts(self.require_actor())

    def get(self, notification_id: Any) -> Notification:
        """One of the actor's notifications, or 404 (never someone else's)."""
        user = self.require_actor()
        nid = _uuid(notification_id)
        notification = self.repository.get_for_recipient(user, nid) if nid else None
        if notification is None:
            raise NotFound("Notification not found.")
        self.authorize(NotificationPolicy(user, notification).can_view())
        return notification

    # ---- state changes (each one is pushed to the user's tabs) ---------

    def mark_read(self, notification_id: Any) -> Notification:
        notification = self.get(notification_id)
        self.authorize(NotificationPolicy(self.actor, notification).can_update())
        changed = self.repository.mark_read(self.actor, [notification.pk])
        if changed:
            publisher.read(self.actor.pk, changed)
        notification.refresh_from_db(fields=["is_read", "read_at", "is_seen", "seen_at"])
        return notification

    def mark_many_read(self, ids: Iterable[Any]) -> list[str]:
        user = self.require_actor()
        valid = [nid for nid in (_uuid(i) for i in ids) if nid]
        changed = self.repository.mark_read(user, valid) if valid else []
        if changed:
            publisher.read(user.pk, changed)
        return changed

    def mark_unread(self, notification_id: Any) -> Notification:
        notification = self.get(notification_id)
        self.authorize(NotificationPolicy(self.actor, notification).can_update())
        if self.repository.mark_unread(self.actor, notification.pk):
            publisher.updated(self.actor, notification.pk)
        notification.refresh_from_db(fields=["is_read", "read_at"])
        return notification

    def mark_all_read(self) -> int:
        user = self.require_actor()
        changed = self.repository.mark_read(user, None)
        if changed:
            publisher.read(user.pk, None)
        return len(changed)

    def mark_all_seen(self) -> int:
        user = self.require_actor()
        count = self.repository.mark_all_seen(user)
        if count:
            publisher.seen(user.pk)
        return count

    def delete(self, notification_id: Any) -> None:
        notification = self.get(notification_id)
        self.authorize(NotificationPolicy(self.actor, notification).can_delete())
        pk = notification.pk
        self.repository.delete_for_recipient(self.actor, pk)
        publisher.deleted(self.actor.pk, pk)
