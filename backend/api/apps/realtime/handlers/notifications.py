"""Inbound notification frames. Same NotificationService as REST, so a change
made over the socket is stored and pushed to the user's other tabs exactly
like one made over HTTP.

    {"type": "notification:seen"}                  the panel was opened
    {"type": "notification:read", "id": "<uuid>"}  one notice
    {"type": "notification:read", "ids": [...]}    several
    {"type": "notification:read", "all": true}     everything
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from channels.db import database_sync_to_async

from ..events import WSEvent

if TYPE_CHECKING:
    from ..consumers import AppSocketConsumer


def _service(user: Any):
    from apps.notifications.services import NotificationService

    return NotificationService(actor=user)


@database_sync_to_async
def _mark_seen(user: Any) -> None:
    _service(user).mark_all_seen()


@database_sync_to_async
def _mark_read(user: Any, content: dict[str, Any]) -> None:
    service = _service(user)
    if content.get("all") is True:
        service.mark_all_read()
        return
    ids = content.get("ids")
    if not isinstance(ids, list):
        ids = [content.get("id")] if content.get("id") else []
    service.mark_many_read(ids[:200])


async def handle_seen(consumer: "AppSocketConsumer", content: dict[str, Any]) -> None:
    await _mark_seen(consumer.user)


async def handle_read(consumer: "AppSocketConsumer", content: dict[str, Any]) -> None:
    await _mark_read(consumer.user, content)


HANDLERS = {
    WSEvent.NOTIFICATION_SEEN: handle_seen,
    WSEvent.NOTIFICATION_READ: handle_read,
}
