"""One websocket per signed-in user. A thin dispatcher:

* inbound frames  -> handlers.INBOUND_HANDLERS[type](consumer, content)
* outbound events -> any group_send whose type is in events.OUTBOUND is
  forwarded to the browser under its WSEvent name (see dispatch()).

Chat, notifications and later calls/live all share this socket. Every frame
in and out is printed (`[ws IN]`, `[ws OUT]`) to make debugging easy.
"""
from __future__ import annotations

import json
import logging
from typing import Any

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.utils import timezone

from apps.accounts.models import User

from .events import OUTBOUND, ChannelsHandler, WSEvent, chat_group, user_group
from .handlers import INBOUND_HANDLERS

logger = logging.getLogger(__name__)


class AppSocketConsumer(AsyncJsonWebsocketConsumer):
    user: User
    joined_chats: set[str]

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #
    async def connect(self):
        self.user = self.scope["user"]
        if not self.user or not self.user.is_authenticated:
            await self.close()
            return

        self.joined_chats = set()
        await self.accept()
        await self.mark_online()

        self.user_group = user_group(self.user.id)
        await self.channel_layer.group_add(self.user_group, self.channel_name)
        for chat_id in await self.get_user_chat_ids():
            await self.join_chat(chat_id)
        logger.info("User %s joined %d chat groups", self.user.id, len(self.joined_chats))

    async def disconnect(self, close_code: int | None):
        self._log("CLOSE", close_code, None)
        for chat_id in list(getattr(self, "joined_chats", ())):
            await self.channel_layer.group_discard(chat_group(chat_id), self.channel_name)
        if hasattr(self, "user_group"):
            await self.channel_layer.group_discard(self.user_group, self.channel_name)
        user = getattr(self, "user", None)
        if user is not None and user.is_authenticated:
            await self.mark_offline()

    async def join_chat(self, chat_id: Any) -> None:
        chat_id = str(chat_id or "")
        if chat_id and chat_id not in self.joined_chats:
            await self.channel_layer.group_add(chat_group(chat_id), self.channel_name)
            self.joined_chats.add(chat_id)

    # ------------------------------------------------------------------ #
    # Inbound: client -> server
    # ------------------------------------------------------------------ #
    async def receive_json(self, content: dict[str, Any], **kwargs):
        msg_type = content.get("type")
        self._log("IN", msg_type, content)
        handler = INBOUND_HANDLERS.get(str(msg_type))
        if handler is None:
            await self.send_error(f"Unknown event type: {msg_type}")
            return
        try:
            await handler(self, content)
        except Exception:  # never let one bad frame kill the socket
            logger.exception("WS handler failed for %s", msg_type)
            await self.send_error("Something went wrong handling this event.")

    async def send_error(self, detail: str) -> None:
        self._log("OUT", WSEvent.ERROR, detail)
        await self.send_json({"type": WSEvent.ERROR, "detail": detail})

    # ------------------------------------------------------------------ #
    # Outbound: server -> client (group_send events)
    # ------------------------------------------------------------------ #
    async def dispatch(self, message):
        """Forward every known group event without one method per event.
        Unknown types fall back to Channels' normal method lookup."""
        handler_key = message.get("type", "")
        ws_type = OUTBOUND.get(handler_key)
        if ws_type is None:
            return await super().dispatch(message)
        data = message.get("data")
        await self._before_push(handler_key, data)
        if handler_key == ChannelsHandler.CHAT_TYPING:
            if (data or {}).get("user_id") == str(self.user.id):
                return  # don't echo typing back to the typer
        if handler_key == ChannelsHandler.CHAT_MESSAGE_SEEN:
            # Read receipts are reciprocal: with them off I don't see others' reads.
            if (data or {}).get("user_id") != str(self.user.id) and not await self.read_receipts_on():
                return
        await self._push(ws_type, data)

    async def _before_push(self, handler_key: str, data: Any) -> None:
        """Join a chat's group the first time we hear about it."""
        if not isinstance(data, dict):
            return
        if handler_key in (ChannelsHandler.CHAT_START, ChannelsHandler.CHAT_MESSAGE_NEW):
            chat = data.get("chat")
            await self.join_chat(chat.get("id") if isinstance(chat, dict) else data.get("chat_id") or chat)
        elif handler_key == ChannelsHandler.CHAT_MESSAGE:
            await self.join_chat(data.get("chat"))

    async def _push(self, msg_type: str, data: Any) -> None:
        self._log("OUT", msg_type, data)
        await self.send_json({"type": msg_type, "data": data})

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    def _log(self, direction: str, msg_type: Any, payload: Any) -> None:
        user = getattr(self, "user", None)
        who = getattr(user, "username", None) or getattr(user, "id", "?")
        try:
            body = json.dumps(payload, default=str, ensure_ascii=False)
        except (TypeError, ValueError):
            body = repr(payload)
        print(f"[ws {direction}] user={who} type={msg_type} payload={body}", flush=True)

    @database_sync_to_async
    def mark_online(self):
        from apps.accounts.models.enums import UserStatus
        self.user.status = UserStatus.ONLINE
        self.user.save(update_fields=["status"])

    @database_sync_to_async
    def mark_offline(self):
        from apps.accounts.models.enums import UserStatus
        self.user.status = UserStatus.AWAY
        self.user.last_active = timezone.now()
        self.user.save(update_fields=["status", "last_active"])

    @database_sync_to_async
    def read_receipts_on(self) -> bool:
        from .policies import read_receipts_enabled
        from apps.accounts.models import User as UserModel
        user = UserModel.objects.select_related("preferences").filter(pk=self.user.pk).first()
        return read_receipts_enabled(user)

    @database_sync_to_async
    def get_user_chat_ids(self):
        from .services import ChatService
        return ChatService(actor=self.user).chat_ids_for_socket()
