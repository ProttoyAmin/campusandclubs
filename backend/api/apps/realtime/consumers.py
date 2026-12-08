from typing import Any
import json
from django.utils import timezone
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from channels.db import database_sync_to_async
from .models import Message, Chat
from apps.accounts.models import User
from .events import ChannelsHandler, WSEvent, chat_group, notification_group
import logging

logger = logging.getLogger(__name__)


class AppSocketConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.user: User = self.scope["user"]  # type: ignore

        if not self.user or not self.user.is_authenticated:
            await self.close()
            return

        self.joined_chats = set()
        await self.accept()
        await self.mark_online()

        # Auto-join all chat groups this user belongs to
        self.user_notification_group = notification_group(self.user.id)
        await self.channel_layer.group_add(self.user_notification_group, self.channel_name)

        chat_ids = await self.get_user_chat_ids()
        for chat_id in chat_ids:
            group_name = chat_group(chat_id)
            await self.channel_layer.group_add(group_name, self.channel_name)
            self.joined_chats.add(str(chat_id))
        logger.info("User %s joined %d chat groups",
                    self.user.id, len(chat_ids))
        logger.info("User %s joined notification group %s",
                    self.user.id, self.user_notification_group)

    async def disconnect(self, code: int | None):
        self._log("CLOSE", code, None)
        # joined_chats only exists if connect() accepted the socket
        for chat_id in list(getattr(self, "joined_chats", ())):
            await self.channel_layer.group_discard(chat_group(chat_id), self.channel_name)
        if hasattr(self, "user_notification_group"):
            await self.channel_layer.group_discard(self.user_notification_group, self.channel_name)
        user = getattr(self, "user", None)
        if user is not None and user.is_authenticated:
            await self.mark_offline()

    # ------------------------------------------------------------------ #
    # Logging helpers: every frame in and out is printed
    # ------------------------------------------------------------------ #
    def _log(self, direction: str, msg_type: Any, payload: Any) -> None:
        user = getattr(self, "user", None)
        who = getattr(user, "username", None) or getattr(user, "id", "?")
        try:
            body = json.dumps(payload, default=str, ensure_ascii=False)
        except (TypeError, ValueError):
            body = repr(payload)
        print(
            f"[ws {direction}] user={who} type={msg_type} payload={body}", flush=True)

    async def _push(self, msg_type: str, data: Any) -> None:
        """Send a frame to this client and print it."""
        self._log("OUT", msg_type, data)
        await self.send_json({"type": msg_type, "data": data})

    # ------------------------------------------------------------------ #
    # Client -> Server (inbound). For now: receive and print everything.
    # Handlers will be added later.
    #
    #   chat:message  {chat_id, data: {content, reply_to}}
    #   chat:typing   {chat_id, is_typing}
    #   chat:seen     {chat_id, message_id}
    # ------------------------------------------------------------------ #
    async def receive_json(self, content: dict[str, Any], **kwargs: Any):
        msg_type = content.get("type")
        self._log("IN", msg_type, content)

        # Kept so the typing indicator keeps working until real handlers exist.
        # Delete this block if you want the consumer to be logging-only.
        if msg_type == WSEvent.CHAT_TYPING:
            await self._relay_typing(content)

    async def _relay_typing(self, content: dict[str, Any]) -> None:
        import uuid

        try:
            chat_id = uuid.UUID(str(content.get("chat_id")))
        except (TypeError, ValueError):
            return
        if str(chat_id) not in getattr(self, "joined_chats", set()):
            return
        await self.channel_layer.group_send(
            chat_group(chat_id),
            {
                "type": ChannelsHandler.CHAT_TYPING,
                "data": {
                    "chat_id": str(chat_id),
                    "user_id": str(self.user.id),
                    "typer_name": self.user.username,
                    "is_typing": bool(content.get("is_typing", True)),
                },
            },
        )

    # ------------------------------------------------------------------ #
    # Server -> Client (outbound). Channels calls these for group_send
    # events ("chat.message" -> chat_message). Each pushes one frame.
    #
    #   chat:start          {chat, message, created}
    #   chat:message        Message
    #   chat:message:seen   {chat_id, user_id, message_id, seen_at}
    #   chat:typing         {chat_id, user_id, typer_name, is_typing}
    #   notification:created  Notification
    # ------------------------------------------------------------------ #
    async def _ensure_joined(self, chat_id: Any) -> None:
        chat_id = str(chat_id or "")
        if chat_id and chat_id not in self.joined_chats:
            await self.channel_layer.group_add(chat_group(chat_id), self.channel_name)
            self.joined_chats.add(chat_id)

    async def chat_message(self, event: dict) -> None:
        data = event.get("data") or {}
        await self._ensure_joined(data.get("chat") if isinstance(data, dict) else None)
        await self._push(WSEvent.CHAT_MESSAGE, data)

    async def chat_start(self, event: dict) -> None:
        data = event.get("data") or {}
        chat_data = data.get("chat") if isinstance(data, dict) else None
        if isinstance(chat_data, dict):
            chat_id = chat_data.get("id")
        else:
            chat_id = (data.get("chat_id") if isinstance(
                data, dict) else None) or chat_data
        await self._ensure_joined(chat_id)
        await self._push(WSEvent.CHAT_START, data)

    async def chat_message_new(self, event: dict) -> None:
        await self.chat_start(event)

    async def chat_message_seen(self, event: dict) -> None:
        await self._push(WSEvent.CHAT_MESSAGE_SEEN, event["data"])

    async def chat_typing(self, event: dict) -> None:
        # Don't echo the typing event back to the sender
        if event["data"].get("user_id") == str(self.user.id):
            return
        await self._push(WSEvent.CHAT_TYPING, event["data"])

    async def notification_created(self, event: dict) -> None:
        await self._push(WSEvent.NOTIFICATION_CREATED, event["data"])

    @database_sync_to_async
    def user_in_room(self, room_id: str):
        return Chat.objects.filter(id=room_id, participants=self.user).exists()

    @database_sync_to_async
    def mark_online(self):
        from apps.accounts.models.enums import UserStatus
        self.user.status = UserStatus.ONLINE
        self.user.save()

    @database_sync_to_async
    def mark_offline(self):
        from apps.accounts.models.enums import UserStatus
        self.user.status = UserStatus.AWAY
        self.user.last_active = timezone.now()
        self.user.save()

    @database_sync_to_async
    def save_message(self, room_id: str, content: str):
        return Message.objects.create(
            room_id=room_id,
            sender=self.user,
            content=content
        )

    @database_sync_to_async
    def get_user_chat_ids(self):
        return list(
            Chat.objects.filter(
                participants__user=self.user
            ).values_list("id", flat=True)
        )
