"""Messages: history, send (text + media), edit, delete, pin."""
from __future__ import annotations

import logging
import uuid
from typing import Any, Iterable, Optional

from django.db import IntegrityError, transaction
from rest_framework.exceptions import ValidationError

from ..dtos import MessageDeleteDTO, MessageEditDTO, MessageListQueryDTO, MessageSendDTO
from ..events import ChannelsHandler
from ..models import ChatParticipant, Message, MessageKind
from ..repositories import MessageRepository
from .base import RealtimeService

logger = logging.getLogger(__name__)


class MessageService(RealtimeService[Message, MessageRepository]):
    repository_class = MessageRepository

    # ------------------------------------------------------------------ #
    # Read
    # ------------------------------------------------------------------ #
    def list_messages(self, dto: MessageListQueryDTO) -> list[Message]:
        """Newest first. Pass the oldest loaded id as ``cursor`` to load the
        previous page ("Load previous messages")."""
        actor = self.require_actor()
        chat = self._chat(dto.chat_id)
        self.authorize(self.chat_policy(chat).can_view())
        me = self._me(chat)
        return self.messages.history_page(
            chat.id,
            viewer_id=actor.id,
            cleared_at=me.cleared_at,
            cursor=dto.cursor,
            before=dto.before,
            limit=dto.limit,
            kind=dto.kind,
        )

    def pinned(self, chat_id: uuid.UUID) -> list[Message]:
        chat = self._chat(chat_id)
        self.authorize(self.chat_policy(chat).can_view())
        return list(self.messages.pinned_for_chat(chat.id))

    # ------------------------------------------------------------------ #
    # Send
    # ------------------------------------------------------------------ #
    def send_message(self, chat_id: uuid.UUID, dto: MessageSendDTO) -> Message:
        """Save and broadcast a message. Retrying with the same
        ``client_msg_id`` returns the first message instead of a duplicate."""
        actor = self.require_actor()
        chat = self._chat(chat_id)
        self.authorize(self.chat_policy(chat).can_send_message())

        if dto.client_msg_id:
            existing = self.messages.get_by_client_msg_id(actor.id, dto.client_msg_id)
            if existing is not None:
                return existing

        if dto.reply_to and not Message.objects.filter(id=dto.reply_to, chat_id=chat.id).exists():
            raise ValidationError({"reply_to": "That message is not in this chat."})

        media = self._media_service()
        for file in dto.files:
            media.validate_file(file)  # fail before anything is saved

        has_media = bool(dto.files) or bool(dto.media_ids)
        recipients = [
            p.user_id for p in chat.participants.all()
            if p.user_id != actor.id
            and p.status in (ChatParticipant.Status.ACCEPTED, ChatParticipant.Status.PENDING)
        ]

        try:
            with transaction.atomic():
                message = self.messages.create_message(
                    chat_id=chat.id,
                    sender_id=actor.id,
                    content=dto.content or "",
                    kind=(MessageKind.POST if dto.shared_post
                          else MessageKind.MEDIA if has_media else MessageKind.TEXT),
                    shared_post_id=dto.shared_post,
                    reply_to_id=dto.reply_to,
                    client_msg_id=dto.client_msg_id,
                    is_encrypted=dto.is_encrypted,
                    encryption=dto.encryption,
                )
                self.messages.create_initial_receipts(
                    message_id=message.id, sender_id=actor.id, recipient_ids=recipients
                )
                self.chats.touch_last_message(chat, message.created_at)
                self._attach_media(message, dto.files, dto.media_ids)
        except IntegrityError:
            # Two retries raced on the same client_msg_id: return the winner.
            if dto.client_msg_id:
                existing = self.messages.get_by_client_msg_id(actor.id, dto.client_msg_id)
                if existing is not None:
                    return existing
            raise

        message = self.messages.reload(message)
        self.publisher.to_chat(chat.id, ChannelsHandler.CHAT_MESSAGE, self.message_payload(message))
        return message

    def create_first_message(self, chat, content: str) -> Message:
        """Used by ChatService.start_chat inside its own transaction."""
        actor = self.require_actor()
        recipients = [p.user_id for p in chat.participants.all() if p.user_id != actor.id]
        message = self.messages.create_message(chat_id=chat.id, sender_id=actor.id, content=content)
        self.messages.create_initial_receipts(message_id=message.id, sender_id=actor.id, recipient_ids=recipients)
        self.chats.touch_last_message(chat, message.created_at)
        return message

    # ------------------------------------------------------------------ #
    # Change
    # ------------------------------------------------------------------ #
    def edit_message(self, dto: MessageEditDTO) -> Message:
        message = self._message(dto.message_id)
        self.authorize(self.message_policy(message).can_edit())
        self.messages.edit(message, dto.content)
        if dto.encryption is not None and message.is_encrypted:
            message.encryption = dto.encryption
            message.save(update_fields=["encryption"])
        message = self.messages.reload(message)
        self.publisher.to_chat(message.chat_id, ChannelsHandler.CHAT_MESSAGE_EDIT, self.message_payload(message))
        return message

    def delete_message(self, dto: MessageDeleteDTO) -> dict[str, Any]:
        actor = self.require_actor()
        message = self._message(dto.message_id)
        policy = self.message_policy(message)
        payload = {"chat_id": str(message.chat_id), "message_id": str(message.id)}

        if dto.for_everyone:
            self.authorize(policy.can_delete_for_everyone())
            with transaction.atomic():
                self.messages.delete_for_everyone(message)
                self._media_service().remove_role(message, self._attachment_role())
            payload["mode"] = "FOR_EVERYONE"
            self.publisher.to_chat(message.chat_id, ChannelsHandler.CHAT_MESSAGE_DELETE, payload)
        else:
            self.authorize(policy.can_delete_for_me())
            self.messages.hide_for(message, actor.id)
            payload["mode"] = "FOR_ME"
            self.publisher.to_user(actor.id, ChannelsHandler.CHAT_MESSAGE_HIDE, payload)
        return payload

    def pin_message(self, message_id: uuid.UUID, pinned: bool) -> Message:
        actor = self.require_actor()
        message = self._message(message_id)
        self.authorize(self.message_policy(message).can_interact())
        self.messages.set_pinned(message, pinned=pinned, by_id=actor.id)
        message = self.messages.reload(message)
        self.publisher.to_chat(message.chat_id, ChannelsHandler.CHAT_MESSAGE_PIN, {
            "chat_id": str(message.chat_id),
            "message_id": str(message.id),
            "is_pinned": message.is_pinned,
            "pinned_at": message.pinned_at.isoformat() if message.pinned_at else None,
            "pinned_by": str(message.pinned_by_id) if message.pinned_by_id else None,
        })
        return message

    # ------------------------------------------------------------------ #
    # Media
    # ------------------------------------------------------------------ #
    @staticmethod
    def _attachment_role():
        from apps.media.models import MediaRole
        return MediaRole.ATTACHMENT

    def _media_service(self):
        from apps.media.services import MediaService
        return MediaService(actor=self.actor)

    def _attach_media(self, message: Message, files: Iterable[Any], media_ids: Iterable[uuid.UUID]) -> None:
        files = list(files or [])
        media_ids = list(media_ids or [])
        if not files and not media_ids:
            return
        media = self._media_service()
        if media_ids:
            media.reuse(media_ids, targets=message, role=self._attachment_role())
        if files:
            # Stored now, or staged for Celery when MEDIA_PROCESS_ASYNC is on;
            # then on_media_ready() re-broadcasts the message.
            media.upload_many(files, targets=message, role=self._attachment_role())

    @classmethod
    def on_media_ready(cls, message_id: uuid.UUID) -> Optional[Message]:
        """Called when Celery finishes storing a message's attachments:
        push the updated message (now with URLs) to the chat."""
        service = cls()
        message = service.messages.get_queryset().filter(id=message_id).first()
        if message is None:
            return None
        service.publisher.to_chat(
            message.chat_id, ChannelsHandler.CHAT_MESSAGE_UPDATE, service.message_payload(message)
        )
        return message
