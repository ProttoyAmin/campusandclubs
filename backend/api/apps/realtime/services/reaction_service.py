"""Message reactions."""
from __future__ import annotations

from typing import Any

from ..dtos import ReactionDTO
from ..events import ChannelsHandler
from ..models import MessageReaction
from ..repositories import ReactionRepository
from .base import RealtimeService


class ReactionService(RealtimeService[MessageReaction, ReactionRepository]):
    repository_class = ReactionRepository

    def react(self, dto: ReactionDTO) -> list[dict[str, Any]]:
        """Add or remove one of my reactions. A user can react with several
        different emojis (like Discord); each one toggles on its own.
        Returns the message's reaction summary and tells the chat."""
        actor = self.require_actor()
        message = self._message(dto.message_id)
        self.authorize(self.message_policy(message).can_interact())

        emoji = (dto.emoji or "").strip()
        if dto.remove or not emoji:
            self.repository.remove_for_user(message.id, actor.id, emoji or None)
        else:
            self.repository.add_for_user(message.id, actor.id, emoji)

        from ..serializers import MessageSerializer
        reactions = MessageSerializer().get_reactions(self.messages.reload(message))
        self.publisher.to_chat(message.chat_id, ChannelsHandler.CHAT_REACTION, {
            "chat_id": str(message.chat_id),
            "message_id": str(message.id),
            "reactions": reactions,
        })
        return reactions
