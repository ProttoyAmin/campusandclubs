"""Shared plumbing for the realtime services.

Layers (top -> bottom):
    views / socket handlers   parse input -> DTO, call a service, serialize output
    services                  use cases: authorize (policies), orchestrate, publish events
    policies                  answer "may this actor do X?" -> Decision
    repositories              all ORM queries (future cache layer plugs in here)
    publisher                 realtime fan-out after commit
"""
from __future__ import annotations

import uuid
from typing import Any, Generic, Optional, TypeVar

from django.db.models import Model
from rest_framework.exceptions import NotFound

from apps.accounts.models import User
from core.repositories.base import BaseRepository
from core.services import BaseService

from ..models import Chat, ChatParticipant, Message
from ..policies import ChatPolicy, MessagePolicy
from ..publisher import EventPublisher, publisher as default_publisher
from ..repositories import ChatParticipantRepository, ChatRepository, MessageRepository

T = TypeVar("T", bound=Model)
RepoT = TypeVar("RepoT", bound=BaseRepository)


class RealtimeService(BaseService[T, RepoT], Generic[T, RepoT]):
    def __init__(
        self,
        actor: Optional[User] = None,
        repository: Optional[RepoT] = None,
        *,
        publisher: Optional[EventPublisher] = None,
    ) -> None:
        super().__init__(actor=actor, repository=repository)
        self.chats = ChatRepository()
        self.participants = ChatParticipantRepository()
        self.messages = MessageRepository()
        self.publisher = publisher or default_publisher

    # ---- lookups that raise 404 --------------------------------------
    def _chat(self, chat_id: uuid.UUID) -> Chat:
        chat = self.chats.get_with_participants(chat_id)
        if chat is None:
            raise NotFound("Chat not found.")
        return chat

    def _message(self, message_id: uuid.UUID, chat_id: Optional[uuid.UUID] = None) -> Message:
        message = self.messages.get_in_chat(message_id, chat_id)
        if message is None:
            raise NotFound("Message not found.")
        return message

    def _me(self, chat: Chat) -> ChatParticipant:
        me = ChatPolicy(self.actor, chat).me
        if me is None:
            raise NotFound("Chat not found.")
        return me

    # ---- policies ----------------------------------------------------
    def chat_policy(self, chat: Chat) -> ChatPolicy:
        return ChatPolicy(self.require_actor(), chat)

    def message_policy(self, message: Message) -> MessagePolicy:
        return MessagePolicy(self.require_actor(), message)

    # ---- serialization for events (no viewer: neutral payloads) ------
    @staticmethod
    def message_payload(message: Message) -> dict[str, Any]:
        from ..serializers import MessageSerializer
        return dict(MessageSerializer(message).data)
