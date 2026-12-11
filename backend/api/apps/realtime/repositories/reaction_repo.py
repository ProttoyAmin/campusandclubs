"""Repository for :class:`~apps.realtime.models.chat.MessageReaction`."""
from __future__ import annotations

import uuid
from typing import Optional

from django.db.models import QuerySet

from core.repositories import BaseRepository

from ..models.chat.reaction import MessageReaction


class ReactionRepository(BaseRepository[MessageReaction]):
    model = MessageReaction

    def for_message(self, message_id: uuid.UUID) -> QuerySet[MessageReaction]:
        return self.get_queryset().filter(message_id=message_id).select_related("user").order_by("created_at")

    def of_user(self, message_id: uuid.UUID, user_id: uuid.UUID) -> Optional[MessageReaction]:
        return self.get_queryset().filter(message_id=message_id, user_id=user_id).first()

    def add_for_user(self, message_id: uuid.UUID, user_id: uuid.UUID, emoji: str) -> MessageReaction:
        """A user can have several different emojis on one message (unique on
        message, user, emoji), so adding one never touches the others."""
        obj, _ = MessageReaction.objects.get_or_create(message_id=message_id, user_id=user_id, emoji=emoji)
        return obj

    def remove_for_user(self, message_id: uuid.UUID, user_id: uuid.UUID, emoji: Optional[str] = None) -> int:
        """Remove one emoji of mine, or all of mine when ``emoji`` is None."""
        qs = self.get_queryset().filter(message_id=message_id, user_id=user_id)
        if emoji:
            qs = qs.filter(emoji=emoji)
        deleted, _ = qs.delete()
        return deleted
