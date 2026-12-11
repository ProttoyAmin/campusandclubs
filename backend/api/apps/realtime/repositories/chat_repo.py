"""Repository for :class:`~apps.realtime.models.chat.Chat`.

``inbox_for`` builds the chat list for one user in a single query, with that
user's personal state (pin, mute, archive, unread...) annotated on each chat.
Caching hook: a core cache can wrap ``inbox_for`` per user later.
"""
from __future__ import annotations

import uuid
from typing import Optional

from django.db.models import (
    BooleanField,
    Count,
    DateTimeField,
    F,
    IntegerField,
    OuterRef,
    Prefetch,
    Q,
    QuerySet,
    Subquery,
    Value,
)
from django.db.models.functions import Coalesce

from core.repositories import BaseRepository

from ..models import Chat, ChatParticipant, Message
from ..models.chat.enums import ChatType
from ..models.chat.message import MessageDeleteMode


class InboxFolder:
    INBOX = "inbox"
    REQUESTS = "requests"
    ARCHIVED = "archived"
    ALL = (INBOX, REQUESTS, ARCHIVED)


class ChatRepository(BaseRepository[Chat]):
    model = Chat

    def get_queryset(self) -> QuerySet[Chat]:
        return (
            super()
            .get_queryset()
            .prefetch_related(
                Prefetch(
                    "participants",
                    queryset=ChatParticipant.objects.select_related("user", "user__preferences"),
                )
            )
        )

    def get_chat_by_id(self, chat_id: uuid.UUID) -> Chat | None:
        return self.get_or_none(id=chat_id)

    def get_with_participants(self, chat_id: uuid.UUID) -> Optional[Chat]:
        return self.get_queryset().filter(id=chat_id).first()

    def find_direct_between(self, user_a: uuid.UUID, user_b: uuid.UUID) -> Optional[Chat]:
        return (
            self.get_queryset()
            .filter(type=ChatType.DIRECT, participants__user_id=user_a)
            .filter(participants__user_id=user_b)
            .first()
        )

    def chat_ids_for_user(self, user_id: uuid.UUID) -> list[uuid.UUID]:
        return list(Chat.objects.filter(participants__user_id=user_id).values_list("id", flat=True))

    def touch_last_message(self, chat: Chat, when) -> Chat:
        chat.last_message_at = when
        chat.save(update_fields=["last_message_at", "updated_at"])
        return chat

    # ------------------------------------------------------------------ #
    # Inbox
    # ------------------------------------------------------------------ #
    def inbox_for(self, user_id: uuid.UUID, folder: str = InboxFolder.INBOX) -> QuerySet[Chat]:
        me = ChatParticipant.objects.filter(chat_id=OuterRef("pk"), user_id=user_id)

        def mine(field: str, output=None):
            return Subquery(me.values(field)[:1], output_field=output)

        qs = (
            self.get_queryset()
            .filter(participants__user_id=user_id)
            .annotate(
                my_status=mine("status"),
                my_is_pinned=mine("is_pinned", BooleanField()),
                my_is_archived=mine("is_archived", BooleanField()),
                my_cleared_at=mine("cleared_at", DateTimeField()),
                my_last_read_at=mine("last_read_at", DateTimeField()),
                my_joined_at=mine("joined_at", DateTimeField()),
            )
        )

        if folder == InboxFolder.REQUESTS:
            qs = qs.filter(my_status=ChatParticipant.Status.PENDING)
        elif folder == InboxFolder.ARCHIVED:
            qs = qs.filter(my_status=ChatParticipant.Status.ACCEPTED, my_is_archived=True)
        else:
            qs = qs.filter(my_status=ChatParticipant.Status.ACCEPTED, my_is_archived=False)

        # "Delete chat" for me: hide until something newer arrives.
        qs = qs.filter(Q(my_cleared_at__isnull=True) | Q(last_message_at__gt=F("my_cleared_at")))

        unread = (
            Message.objects.filter(
                chat_id=OuterRef("pk"),
                created_at__gt=Coalesce(OuterRef("my_last_read_at"), OuterRef("my_joined_at")),
            )
            .exclude(sender_id=user_id)
            .exclude(deleted_mode=MessageDeleteMode.FOR_EVERYONE)
            .order_by()
            .values("chat_id")
            .annotate(c=Count("id"))
            .values("c")[:1]
        )
        last_id = Message.objects.filter(chat_id=OuterRef("pk")).order_by("-created_at").values("id")[:1]

        return (
            qs.annotate(
                unread_count=Coalesce(Subquery(unread, output_field=IntegerField()), Value(0)),
                last_message_id=Subquery(last_id),
            )
            .distinct()
            .order_by("-my_is_pinned", F("last_message_at").desc(nulls_last=True), "-created_at")
        )

    def unread_totals(self, user_id: uuid.UUID) -> dict[str, int]:
        """For the sidebar badge: chats with unread messages and total unread."""
        chats = list(self.inbox_for(user_id, InboxFolder.INBOX).values("id", "unread_count"))
        marked = set(
            ChatParticipant.objects.filter(user_id=user_id, marked_unread=True).values_list("chat_id", flat=True)
        )
        unread_chats = sum(1 for c in chats if c["unread_count"] > 0 or c["id"] in marked)
        requests = self.inbox_for(user_id, InboxFolder.REQUESTS).count()
        return {
            "chats": unread_chats,
            "messages": sum(c["unread_count"] for c in chats),
            "requests": requests,
        }
