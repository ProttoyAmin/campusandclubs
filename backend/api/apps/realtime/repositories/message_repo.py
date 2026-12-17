"""Repository for :class:`~apps.realtime.models.chat.Message`, its receipts
and per-user "deleted for me" rows.

Caching: this is the layer a future core cache plugs into (e.g. cache
``history_page`` first pages per chat, invalidated by MessageService).
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Iterable, Optional, Sequence

from django.db.models import Exists, OuterRef, Prefetch, Q, QuerySet
from django.utils import timezone

from core.repositories import BaseRepository

from ..models.chat.message import Message, MessageDeleteMode, MessageStatus
from ..models.chat.participants import ChatParticipant
from ..models.chat.reaction import MessageReaction
from ..models.chat.user_hidden import UserMessageHidden


class MessageRepository(BaseRepository[Message]):
    model = Message

    # ------------------------------------------------------------------ #
    # Query helpers
    # ------------------------------------------------------------------ #
    def get_queryset(self) -> QuerySet[Message]:
        from apps.media.models import Media

        return (
            super()
            .get_queryset()
            .select_related("sender", "reply_to", "reply_to__sender", "pinned_by", "shared_post")
            .prefetch_related(
                Prefetch("reactions", queryset=MessageReaction.objects.select_related("user").order_by("created_at")),
                Prefetch(
                    "statuses",
                    queryset=MessageStatus.objects.select_related("user", "user__preferences"),
                ),
                Prefetch(
                    "media",
                    queryset=Media.objects.filter(removed_at__isnull=True).order_by("position"),
                ),
            )
        )

    def get_in_chat(self, message_id: uuid.UUID, chat_id: Optional[uuid.UUID] = None) -> Optional[Message]:
        qs = self.get_queryset().select_related("chat").filter(id=message_id)
        if chat_id is not None:
            qs = qs.filter(chat_id=chat_id)
        return qs.first()

    def for_chat(
        self,
        chat_id: uuid.UUID,
        *,
        viewer_id: Optional[uuid.UUID] = None,
        cleared_at: Optional[datetime] = None,
    ) -> QuerySet[Message]:
        """Messages in a chat as ``viewer_id`` sees them: without their
        "deleted for me" rows and without anything before their "delete chat".
        FOR_EVERYONE tombstones stay (rendered as "message deleted")."""
        qs = self.get_queryset().filter(chat_id=chat_id)
        if viewer_id is not None:
            hidden = UserMessageHidden.objects.filter(user_id=viewer_id, message_id=OuterRef("id"))
            qs = qs.annotate(_hidden=Exists(hidden)).filter(_hidden=False)
        if cleared_at is not None:
            qs = qs.filter(created_at__gt=cleared_at)
        return qs

    def history_page(
        self,
        chat_id: uuid.UUID,
        *,
        viewer_id: uuid.UUID,
        cleared_at: Optional[datetime] = None,
        cursor: Optional[uuid.UUID] = None,
        before: bool = True,
        limit: int = 50,
        kind: Optional[str] = None,
    ) -> list[Message]:
        """Cursor pagination, newest first.

        * ``before=True`` (default) loads messages older than ``cursor``
          ("Load previous messages").
        * ``before=False`` loads newer ones (catch-up after a reconnect).
        """
        qs = self.for_chat(chat_id, viewer_id=viewer_id, cleared_at=cleared_at)
        if kind:
            qs = qs.filter(kind=kind, deleted_at__isnull=True)
        if cursor:
            anchor = Message.objects.filter(id=cursor, chat_id=chat_id).only("created_at").first()
            if anchor is not None:
                op = "lt" if before else "gt"
                qs = qs.filter(**{f"created_at__{op}": anchor.created_at})
        if before:
            return list(qs.order_by("-created_at")[:limit])
        # newest-first like the default page
        return list(reversed(list(qs.order_by("created_at")[:limit])))

    def latest_for_chat(self, chat_id: uuid.UUID) -> Optional[Message]:
        return Message.objects.filter(chat_id=chat_id).order_by("-created_at").first()

    def get_by_client_msg_id(self, sender_id: uuid.UUID, client_msg_id: uuid.UUID) -> Optional[Message]:
        """Idempotency lookup for retries."""
        return self.get_queryset().filter(sender_id=sender_id, client_msg_id=client_msg_id).first()

    def reload(self, message: Message) -> Message:
        """Fresh copy with every relation the serializer needs."""
        return self.get_queryset().select_related("chat").get(pk=message.pk)

    # ------------------------------------------------------------------ #
    # Mutations
    # ------------------------------------------------------------------ #
    def create_message(
        self,
        *,
        chat_id: uuid.UUID,
        sender_id: uuid.UUID,
        content: str,
        kind: str = "text",
        reply_to_id: Optional[uuid.UUID] = None,
        client_msg_id: Optional[uuid.UUID] = None,
        is_encrypted: bool = False,
        encryption: Optional[dict] = None,
        shared_post_id: Optional[uuid.UUID] = None,
    ) -> Message:
        return Message.objects.create(
            shared_post_id=shared_post_id,
            chat_id=chat_id,
            sender_id=sender_id,
            content=content,
            kind=kind,
            reply_to_id=reply_to_id,
            client_msg_id=client_msg_id,
            is_encrypted=is_encrypted,
            encryption=encryption,
        )

    def edit(self, message: Message, content: str) -> Message:
        message.content = content
        message.edited_at = timezone.now()
        message.save(update_fields=["content", "edited_at"])
        return message

    def delete_for_everyone(self, message: Message) -> Message:
        message.deleted_mode = MessageDeleteMode.FOR_EVERYONE
        message.deleted_at = timezone.now()
        message.content = ""
        message.encryption = None
        message.is_pinned = False
        message.save(update_fields=["deleted_mode", "deleted_at", "content", "encryption", "is_pinned"])
        return message

    def hide_for(self, message: Message, user_id: uuid.UUID) -> None:
        UserMessageHidden.objects.get_or_create(message=message, user_id=user_id)

    def set_pinned(self, message: Message, *, pinned: bool, by_id: uuid.UUID) -> Message:
        message.is_pinned = pinned
        message.pinned_at = timezone.now() if pinned else None
        message.pinned_by_id = by_id if pinned else None
        message.save(update_fields=["is_pinned", "pinned_at", "pinned_by"])
        return message

    def pinned_for_chat(self, chat_id: uuid.UUID) -> QuerySet[Message]:
        return self.get_queryset().filter(chat_id=chat_id, is_pinned=True).order_by("-pinned_at")

    # ---- receipts ------------------------------------------------------
    def create_initial_receipts(
        self, *, message_id: uuid.UUID, sender_id: uuid.UUID, recipient_ids: Sequence[uuid.UUID]
    ) -> None:
        """SENT receipts for every recipient; the sender's own is SEEN."""
        now = timezone.now()
        rows = [
            MessageStatus(message_id=message_id, user_id=sender_id,
                          status=MessageStatus.Status.SEEN, delivered_at=now, seen_at=now)
        ] + [
            MessageStatus(message_id=message_id, user_id=uid, status=MessageStatus.Status.SENT)
            for uid in recipient_ids
        ]
        MessageStatus.objects.bulk_create(rows, ignore_conflicts=True)

    def mark_chat_seen_until(self, *, chat_id: uuid.UUID, user_id: uuid.UUID, anchor: Message) -> int:
        """Mark every message from others in ``chat_id`` up to and including
        ``anchor`` as SEEN by ``user_id``. Returns how many receipts changed.

        Receipts already exist as SENT (created on send), so this is an
        UPDATE; rows that are somehow missing are created afterwards.
        """
        now = timezone.now()
        in_range = Q(message__chat_id=chat_id, message__created_at__lte=anchor.created_at)

        changed = MessageStatus.objects.filter(in_range, user_id=user_id).exclude(
            status=MessageStatus.Status.SEEN
        ).update(status=MessageStatus.Status.SEEN, seen_at=now, delivered_at=now)

        # Backfill receipts for messages that never got one (older data).
        have = MessageStatus.objects.filter(in_range, user_id=user_id).values("message_id")
        missing_ids = list(
            Message.objects.filter(chat_id=chat_id, created_at__lte=anchor.created_at)
            .exclude(sender_id=user_id)
            .exclude(id__in=have)
            .values_list("id", flat=True)
        )
        if missing_ids:
            MessageStatus.objects.bulk_create(
                [
                    MessageStatus(message_id=mid, user_id=user_id, status=MessageStatus.Status.SEEN,
                                  delivered_at=now, seen_at=now)
                    for mid in missing_ids
                ],
                ignore_conflicts=True,
            )
        return changed + len(missing_ids)

    def seen_receipts(self, message: Message) -> QuerySet[MessageStatus]:
        return (
            MessageStatus.objects.filter(message=message, status=MessageStatus.Status.SEEN)
            .exclude(user_id=message.sender_id)
            .select_related("user", "user__preferences")
            .order_by("seen_at")
        )

    def unread_count(
        self,
        *,
        chat_id: uuid.UUID,
        user_id: uuid.UUID,
        since: Optional[datetime],
    ) -> int:
        qs = Message.objects.filter(chat_id=chat_id).exclude(sender_id=user_id).exclude(
            deleted_mode=MessageDeleteMode.FOR_EVERYONE
        )
        if since is not None:
            qs = qs.filter(created_at__gt=since)
        return qs.count()
