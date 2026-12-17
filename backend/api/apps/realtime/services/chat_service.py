"""Chats: inbox, starting chats, requests, membership and personal state
(pin / mute / archive / read-unread / delete for me)."""
from __future__ import annotations

import logging
import uuid
from datetime import timedelta
from typing import Any, Optional

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from apps.accounts.models import User

from ..dtos import ChatActionDTO, ChatFlagDTO, ChatMuteDTO, ChatStartDTO, GroupChatCreateDTO, ReceiptDTO
from ..events import ChannelsHandler
from ..models import Chat, ChatParticipant, Message
from ..models.chat.enums import ChatType
from ..policies import ChatPolicy
from ..repositories import ChatRepository, InboxFolder
from .base import RealtimeService

logger = logging.getLogger(__name__)


class ChatService(RealtimeService[Chat, ChatRepository]):
    repository_class = ChatRepository

    # ------------------------------------------------------------------ #
    # Read
    # ------------------------------------------------------------------ #
    def list_chats(self, folder: str = InboxFolder.INBOX) -> list[Chat]:
        """Inbox / requests / archived for the actor, pinned first, with
        unread counts and last messages loaded in bulk."""
        actor = self.require_actor()
        if folder not in InboxFolder.ALL:
            raise ValidationError({"folder": f"Use one of: {', '.join(InboxFolder.ALL)}."})
        chats = list(self.repository.inbox_for(actor.id, folder))
        self._attach_last_messages(chats)
        return chats

    def unread_totals(self) -> dict[str, int]:
        return self.repository.unread_totals(self.require_actor().id)

    def get_chat(self, chat_id: uuid.UUID) -> Chat:
        actor = self.require_actor()
        chat = self._chat(chat_id)
        self.authorize(self.chat_policy(chat).can_view())
        me = self._me(chat)
        chat.unread_count = self.messages.unread_count(  # type: ignore[attr-defined]
            chat_id=chat.id, user_id=actor.id, since=me.last_read_at or me.joined_at
        )
        return chat

    def chat_ids_for_socket(self) -> list[uuid.UUID]:
        """Groups a socket joins on connect: every chat the user is in."""
        return self.repository.chat_ids_for_user(self.require_actor().id)

    def _attach_last_messages(self, chats: list[Chat]) -> None:
        ids = [c.last_message_id for c in chats if getattr(c, "last_message_id", None)]  # type: ignore[attr-defined]
        by_id = self.messages.get_queryset().in_bulk(ids) if ids else {}
        for c in chats:
            c._last_message = by_id.get(getattr(c, "last_message_id", None))  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ #
    # Start / create
    # ------------------------------------------------------------------ #
    def start_chat(self, dto: ChatStartDTO) -> tuple[Chat, bool, Message]:
        """Get-or-create a DM (or create a small group) and send the first message."""
        actor = self.require_actor()
        ids = [uid for uid in dict.fromkeys(dto.participant_ids) if uid != actor.id]
        if not ids:
            raise ValidationError("Cannot start a chat with yourself only.")
        others = list(User.objects.filter(id__in=ids))
        if len(others) != len(ids):
            raise ValidationError("One or more users not found.")

        policy = ChatPolicy(actor, None)
        for other in others:
            self.authorize(policy.can_start_chat_with(other))

        is_group = len(others) > 1
        chat: Optional[Chat] = None
        if not is_group:
            chat = self.repository.find_direct_between(actor.id, others[0].id)
            if chat is not None:
                self.authorize(self.chat_policy(chat).can_send_message())

        from .message_service import MessageService
        with transaction.atomic():
            created = chat is None
            if created:
                chat = Chat.objects.create(
                    type=ChatType.GROUP if is_group else ChatType.DIRECT,
                    name=(dto.name or None) if is_group else others[0].username,
                )
                self.participants.add(chat_id=chat.id, user_id=actor.id, is_admin=is_group, is_owner=is_group)
                for other in others:
                    auto_accept = is_group or policy.can_start_dm(other)
                    self.participants.add(
                        chat_id=chat.id,
                        user_id=other.id,
                        status=ChatParticipant.Status.ACCEPTED if auto_accept else ChatParticipant.Status.PENDING,
                    )
                chat = self._chat(chat.id)
            message = MessageService(actor=actor, publisher=self.publisher).create_first_message(chat, dto.content)

        chat = self._chat(chat.id)
        message = self.messages.reload(message)
        from ..serializers import ChatSerializer
        payload = {
            "chat": dict(ChatSerializer(chat).data),
            "message": self.message_payload(message),
            "created": created,
        }
        self.publisher.to_users(self.participants.user_ids(chat.id), ChannelsHandler.CHAT_START, payload)
        return chat, created, message

    def create_group(self, dto: GroupChatCreateDTO) -> Chat:
        actor = self.require_actor()
        member_ids = set(dto.participant_ids) - {actor.id}
        members = list(User.objects.filter(id__in=member_ids))
        if not members:
            raise ValidationError("Add at least one other member.")
        policy = ChatPolicy(actor, None)
        members = [m for m in members if policy.can_start_chat_with(m).allowed]
        with transaction.atomic():
            chat = Chat.objects.create(type=ChatType.GROUP, name=dto.name)
            self.participants.add(chat_id=chat.id, user_id=actor.id, is_admin=True, is_owner=True)
            self.participants.bulk_add(chat.id, [m.id for m in members])
        chat = self._chat(chat.id)
        from ..serializers import ChatSerializer
        self.publisher.to_users(self.participants.user_ids(chat.id), ChannelsHandler.CHAT_START,
                                {"chat": dict(ChatSerializer(chat).data), "message": None, "created": True})
        return chat

    # ------------------------------------------------------------------ #
    # Requests and membership
    # ------------------------------------------------------------------ #
    def accept_chat(self, dto: ChatActionDTO) -> Chat:
        chat = self._chat(dto.chat_id)
        self.authorize(self.chat_policy(chat).can_respond_to_request())
        self.participants.update_status(self._me(chat), status=ChatParticipant.Status.ACCEPTED)
        self._state_changed(chat)
        return self._chat(chat.id)

    def decline_chat(self, dto: ChatActionDTO) -> None:
        chat = self._chat(dto.chat_id)
        self.authorize(self.chat_policy(chat).can_respond_to_request())
        self.participants.update_status(self._me(chat), status=ChatParticipant.Status.DECLINED)
        self._state_changed(chat)

    def leave_chat(self, chat_id: uuid.UUID) -> None:
        chat = self._chat(chat_id)
        self.authorize(self.chat_policy(chat).can_leave())
        self.participants.update_status(self._me(chat), status=ChatParticipant.Status.LEFT)
        self._state_changed(chat)

    def block_chat(self, chat_id: uuid.UUID) -> None:
        chat = self._chat(chat_id)
        self.authorize(self.chat_policy(chat).can_block())
        self.participants.update_status(self._me(chat), status=ChatParticipant.Status.BLOCKED)
        self._state_changed(chat)

    # ------------------------------------------------------------------ #
    # Personal state
    # ------------------------------------------------------------------ #
    def pin_chat(self, dto: ChatFlagDTO) -> Chat:
        return self._set(dto.chat_id, is_pinned=dto.value, pinned_at=timezone.now() if dto.value else None)

    def archive_chat(self, dto: ChatFlagDTO) -> Chat:
        return self._set(dto.chat_id, is_archived=dto.value, archived_at=timezone.now() if dto.value else None)

    def mute_chat(self, dto: ChatMuteDTO) -> Chat:
        if not dto.muted:
            return self._set(dto.chat_id, is_muted=False, muted_until=None)
        until = timezone.now() + timedelta(hours=dto.hours) if dto.hours else None
        return self._set(dto.chat_id, is_muted=True, muted_until=until)

    def mark_unread(self, dto: ChatFlagDTO) -> Chat:
        """value=True: mark as unread. value=False: mark as read (marks the
        latest message seen, which also clears the unread mark)."""
        if dto.value:
            return self._set(dto.chat_id, marked_unread=True)
        from .receipt_service import ReceiptService
        ReceiptService(actor=self.actor, publisher=self.publisher).mark_seen(ReceiptDTO(chat_id=dto.chat_id))
        return self._set(dto.chat_id, marked_unread=False)

    def delete_for_me(self, chat_id: uuid.UUID) -> None:
        """Hide the chat and its history for me. It comes back (empty of old
        messages) when someone sends a new one."""
        now = timezone.now()
        self._set(chat_id, cleared_at=now, hidden_at=now, is_pinned=False, is_archived=False, marked_unread=False)

    def clear_history(self, chat_id: uuid.UUID) -> Chat:
        """Hide the history for me; the chat stays in my inbox."""
        return self._set(chat_id, cleared_at=timezone.now(), marked_unread=False)

    def rename(self, chat_id: uuid.UUID, name: str | None) -> Chat:
        """Set (or clear, with an empty name) the chat's name for everyone."""
        chat = self._chat(chat_id)
        self.authorize(self.chat_policy(chat).can_rename())
        chat.name = (name or "").strip()[:100] or None
        chat.save(update_fields=["name", "updated_at"])
        self.publisher.to_chat(chat.id, ChannelsHandler.CHAT_RENAME, {"chat_id": str(chat.id), "name": chat.name})
        return self.get_chat(chat.id)

    def delete_for_everyone(self, chat_id: uuid.UUID) -> None:
        """Group admins: delete the chat and its messages for every member."""
        chat = self._chat(chat_id)
        self.authorize(self.chat_policy(chat).can_delete_for_everyone())
        member_ids = [p.user_id for p in self.participants.for_chat(chat.id)]
        self.publisher.to_users(member_ids, ChannelsHandler.CHAT_DELETE, {"chat_id": str(chat.id)})
        chat.delete()

    def _set(self, chat_id: uuid.UUID, **fields: Any) -> Chat:
        chat = self._chat(chat_id)
        self.authorize(self.chat_policy(chat).can_manage_own_state())
        self.participants.set_flags(self._me(chat), **fields)
        chat = self.get_chat(chat.id) if "cleared_at" not in fields else chat
        self._state_changed(chat)
        return chat

    def _state_changed(self, chat: Chat) -> None:
        """Tell my other tabs/devices that my view of this chat changed."""
        actor = self.require_actor()
        me = next((p for p in self.participants.for_chat(chat.id) if p.user_id == actor.id), None)
        if me is None:
            return
        self.publisher.to_user(actor.id, ChannelsHandler.CHAT_UPDATE, {
            "chat_id": str(chat.id),
            "me": {
                "status": me.status,
                "is_pinned": me.is_pinned,
                "is_muted": me.is_currently_muted,
                "muted_until": me.muted_until.isoformat() if me.muted_until else None,
                "is_archived": me.is_archived,
                "marked_unread": me.marked_unread,
                "cleared_at": me.cleared_at.isoformat() if me.cleared_at else None,
            },
        })
