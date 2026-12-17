"""Inbound post frames.

    {"type": "post:view", "items": [{"id": "<post uuid>", "source": "feed"}, ...]}

The browser batches posts that were at least half on screen for a second
(or opened) and sends them every ~10 s or when the tab hides. Counting
rules live in apps.posts.services.view_service.
"""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from channels.db import database_sync_to_async

from ..events import WSEvent

if TYPE_CHECKING:
    from ..consumers import AppSocketConsumer

logger = logging.getLogger(__name__)


def _record(user: Any, items: list[Any]) -> None:
    from apps.posts.services.view_service import ViewRecorder

    recorder = ViewRecorder()
    if recorder.record(user, items):
        # Without a Celery beat (dev), whoever finds the slot free flushes.
        try:
            recorder.maybe_flush()
        except Exception:
            logger.exception("post view flush failed")


async def handle_view(consumer: "AppSocketConsumer", content: dict[str, Any]) -> None:
    items = content.get("items")
    if not isinstance(items, list) or not items:
        return
    try:
        await database_sync_to_async(_record)(consumer.user, items)
    except Exception:
        # Views are best effort: never break the socket over them.
        logger.exception("post:view failed")


HANDLERS = {
    WSEvent.POST_VIEW: handle_view,
}
