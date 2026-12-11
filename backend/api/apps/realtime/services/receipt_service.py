"""Read receipts ("seen")."""
from __future__ import annotations

from typing import Any, Optional

from django.db import transaction
from django.utils import timezone

from ..events import ChannelsHandler
from ..dtos import ReceiptDTO
from ..models import Message, MessageStatus
from ..policies import read_receipts_enabled
from ..repositories import MessageRepository
from .base import RealtimeService


class ReceiptService(RealtimeService[Message, MessageRepository]):
    repository_class = MessageRepository

    def mark_seen(self, dto: ReceiptDTO) -> Optional[dict[str, Any]]:
        """Mark everything up to ``dto.message_id`` (default: the latest
        message) as seen by the actor, move their read watermark and tell the
        chat. Idempotent: nothing is published when nothing changed.

        With read receipts off, the event only goes to the actor's own tabs
        (so their unread state syncs) and never to the other members.
        """
        actor = self.require_actor()
        chat = self._chat(dto.chat_id)
        self.authorize(self.chat_policy(chat).can_view())
        me = self._me(chat)

        anchor = (
            self.messages.get_in_chat(dto.message_id, chat.id) if dto.message_id
            else self.messages.latest_for_chat(chat.id)
        )
        if anchor is None:
            if me.marked_unread:
                self.participants.set_flags(me, marked_unread=False)
            return None

        with transaction.atomic():
            changed = self.messages.mark_chat_seen_until(chat_id=chat.id, user_id=actor.id, anchor=anchor)
            moved = self.participants.advance_read_watermark(me, anchor.created_at)
            if me.marked_unread:
                self.participants.set_flags(me, marked_unread=False)

        if not (changed or moved):
            return None

        payload = {
            "chat_id": str(chat.id),
            "user_id": str(actor.id),
            "message_id": str(anchor.id),
            "seen_at": timezone.now().isoformat(),
        }
        if read_receipts_enabled(actor):
            self.publisher.to_chat(chat.id, ChannelsHandler.CHAT_MESSAGE_SEEN, payload)
        else:
            self.publisher.to_user(actor.id, ChannelsHandler.CHAT_MESSAGE_SEEN, payload)
        return payload

    def seen_by(self, message_id) -> list[MessageStatus]:
        """Who has seen a message (for the "Seen by" dialog). Empty when the
        viewer has read receipts off; readers with receipts off are left out."""
        actor = self.require_actor()
        message = self._message(message_id)
        self.authorize(self.message_policy(message).can_view())
        if not read_receipts_enabled(actor):
            return []
        return [r for r in self.messages.seen_receipts(message) if read_receipts_enabled(r.user)]
