"""Inbound chat socket events."""
from __future__ import annotations

import logging
import uuid
from typing import TYPE_CHECKING, Any, Optional

from channels.db import database_sync_to_async
from rest_framework.exceptions import APIException

from ..dtos import ReceiptDTO
from ..events import ChannelsHandler, WSEvent, chat_group

if TYPE_CHECKING:
    from ..consumers import AppSocketConsumer

logger = logging.getLogger(__name__)


def _uuid(value: Any) -> Optional[uuid.UUID]:
    try:
        return uuid.UUID(str(value))
    except (TypeError, ValueError):
        return None


async def handle_typing(consumer: "AppSocketConsumer", content: dict[str, Any]) -> None:
    """chat:typing {chat_id, is_typing} -> relayed to the other members.
    (Same behaviour as before; only moved out of the consumer.)"""
    chat_id = _uuid(content.get("chat_id"))
    if chat_id is None or str(chat_id) not in consumer.joined_chats:
        return
    await consumer.channel_layer.group_send(
        chat_group(chat_id),
        {
            "type": ChannelsHandler.CHAT_TYPING,
            "data": {
                "chat_id": str(chat_id),
                "user_id": str(consumer.user.id),
                "typer_name": consumer.user.username,
                "is_typing": bool(content.get("is_typing", True)),
            },
        },
    )


async def handle_seen(consumer: "AppSocketConsumer", content: dict[str, Any]) -> None:
    """chat:seen {chat_id, message_id?} -> ReceiptService.mark_seen (same as REST)."""
    chat_id = _uuid(content.get("chat_id"))
    if chat_id is None:
        return
    dto = ReceiptDTO(chat_id=chat_id, message_id=_uuid(content.get("message_id")))
    try:
        await _mark_seen(consumer.user, dto)
    except APIException as exc:
        await consumer.send_error(str(exc.detail))


@database_sync_to_async
def _mark_seen(user, dto: ReceiptDTO):
    from ..services import ReceiptService
    return ReceiptService(actor=user).mark_seen(dto)


async def handle_message(consumer: "AppSocketConsumer", content: dict[str, Any]) -> None:
    """chat:message: messages are sent over REST (validation, files,
    idempotency). The socket copy is only logged."""
    return None


HANDLERS = {
    WSEvent.CHAT_TYPING: handle_typing,
    WSEvent.CHAT_SEEN: handle_seen,
    WSEvent.CHAT_MESSAGE: handle_message,
}
