"""EventPublisher: the only thing services use to push realtime events.

Services never touch the channel layer. They call e.g.
``publisher.to_chat(chat_id, ChannelsHandler.CHAT_MESSAGE, payload)`` and the
publisher sends it after the DB transaction commits (see broadcast.py).

Swap/extend the transport here (Redis in prod, InMemory in dev is chosen by
CHANNEL_LAYERS settings; push notifications / analytics hooks can be added
here later) without touching any service.
"""
from __future__ import annotations

import logging
from typing import Any, Iterable
from uuid import UUID

from .broadcast import broadcast_sync, broadcast_to_user_sync

logger = logging.getLogger(__name__)


class EventPublisher:
    def to_chat(self, chat_id: UUID | str, handler: str, data: dict[str, Any]) -> None:
        """Every connected member of the chat (members auto-join on connect)."""
        broadcast_sync(chat_id, handler, data)  # type: ignore[arg-type]

    def to_user(self, user_id: UUID | str, handler: str, data: dict[str, Any]) -> None:
        """Every open tab/device of one user."""
        broadcast_to_user_sync(user_id, handler, data)  # type: ignore[arg-type]

    def to_users(self, user_ids: Iterable[UUID | str], handler: str, data: dict[str, Any]) -> None:
        for uid in user_ids:
            self.to_user(uid, handler, data)


publisher = EventPublisher()
