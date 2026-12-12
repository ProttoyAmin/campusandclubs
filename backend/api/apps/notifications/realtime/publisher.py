"""
Push notification changes over the existing realtime socket.

There is no notification socket. Every connection of a user already joins
that user's group (apps.realtime.events.user_group); the publisher sends
group events whose keys are mapped in apps.realtime.events.OUTBOUND, and
AppSocketConsumer forwards them to the browser unchanged.

Every event carries the recipient's fresh `counts`, so a tab can update its
badge without asking. Items use NotificationSerializer, the same shape as the
REST list, so the browser can put them straight into its cache.

All sends run after the surrounding transaction commits, and never raise:
the database is the source of truth, a missed push is fixed by the next fetch.
"""
from __future__ import annotations

import logging
from types import SimpleNamespace
from typing import Any, Callable, Iterable

from django.db import transaction

logger = logging.getLogger(__name__)


def _after_commit(fn: Callable[[], None]) -> None:
    def run() -> None:
        try:
            fn()
        except Exception:  # pragma: no cover - logged, never raised
            logger.warning("Notification push failed", exc_info=True)

    transaction.on_commit(run)


class NotificationPublisher:
    # ---- helpers -------------------------------------------------------

    @staticmethod
    def _send(user_id: Any, key: str, data: dict[str, Any]) -> None:
        from apps.realtime.broadcast import broadcast_to_user_sync

        broadcast_to_user_sync(user_id=user_id, event_type=key, data=data)

    @staticmethod
    def _counts(user_id: Any) -> dict[str, int]:
        from apps.notifications.repositories import NotificationRepository

        return NotificationRepository().counts(user_id)

    @staticmethod
    def _item(recipient: Any, notification_id: Any) -> dict[str, Any] | None:
        from apps.notifications.repositories import NotificationRepository
        from apps.notifications.serializers import NotificationSerializer

        n = NotificationRepository().get_for_recipient(recipient, notification_id)
        if n is None:
            return None
        # The serializer reads the viewer from request.user (follow status, own email).
        context = {"request": SimpleNamespace(user=recipient)}
        return dict(NotificationSerializer(n, context=context).data)

    # ---- events --------------------------------------------------------

    def created(self, recipient: Any, notification_id: Any) -> None:
        self._item_event(recipient, notification_id, "NOTIFICATION_CREATED")

    def updated(self, recipient: Any, notification_id: Any) -> None:
        """An existing notice changed (a new actor joined, marked unread)."""
        self._item_event(recipient, notification_id, "NOTIFICATION_UPDATED")

    def read(self, recipient_id: Any, ids: Iterable[Any] | None) -> None:
        """`ids=None` = every notification was marked read."""
        from apps.realtime.events import ChannelsHandler

        id_list = None if ids is None else [str(i) for i in ids]

        def push() -> None:
            data: dict[str, Any] = {"counts": self._counts(recipient_id)}
            if id_list is None:
                data["all"] = True
            else:
                data["ids"] = id_list
            self._send(recipient_id, ChannelsHandler.NOTIFICATION_READ, data)

        _after_commit(push)

    def seen(self, recipient_id: Any) -> None:
        from apps.realtime.events import ChannelsHandler

        _after_commit(lambda: self._send(
            recipient_id, ChannelsHandler.NOTIFICATION_SEEN, {"counts": self._counts(recipient_id)}))

    def deleted(self, recipient_id: Any, notification_id: Any) -> None:
        from apps.realtime.events import ChannelsHandler

        nid = str(notification_id)
        _after_commit(lambda: self._send(
            recipient_id, ChannelsHandler.NOTIFICATION_DELETED, {"id": nid, "counts": self._counts(recipient_id)}))

    # ---- shared --------------------------------------------------------

    def _item_event(self, recipient: Any, notification_id: Any, key_name: str) -> None:
        from apps.realtime.events import ChannelsHandler

        key = getattr(ChannelsHandler, key_name)

        def push() -> None:
            item = self._item(recipient, notification_id)
            if item is None:
                return
            self._send(recipient.pk, key, {"notification": item, "counts": self._counts(recipient.pk)})

        _after_commit(push)


publisher = NotificationPublisher()
