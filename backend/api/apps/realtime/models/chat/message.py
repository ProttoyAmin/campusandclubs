from django.conf import settings
from django.contrib.contenttypes.fields import GenericRelation
from django.db import models
from django.db.models import Q
from typing import TYPE_CHECKING
from core.ids import UUIDv7PrimaryKey

if TYPE_CHECKING:
    from django.db.models.fields.related_descriptors import RelatedManager
    from .reaction import MessageReaction


class MessageDeleteMode(models.TextChoices):
    """Describes how a deleted message should be treated."""

    NONE = "NONE", "Not deleted"
    FOR_ME = "FOR_ME", "Deleted for me"
    FOR_EVERYONE = "FOR_EVERYONE", "Deleted for everyone"


class MessageKind(models.TextChoices):
    TEXT = "text", "Text"
    MEDIA = "media", "Media"          # attachments, optional caption in `content`
    SYSTEM = "system", "System"       # "X accepted the request", "Y left", call logs later
    POST = "post", "Shared post"      # `shared_post` set; optional note in `content`


class Message(models.Model):

    id = UUIDv7PrimaryKey()
    chat = models.ForeignKey("realtime.Chat", on_delete=models.CASCADE, related_name="messages")
    # SET_NULL: messages stay in other people's chats after the sender deletes
    # their account; they're shown as from "Unavailable account".
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="sent_messages")
    kind = models.CharField(max_length=10, choices=MessageKind.choices, default=MessageKind.TEXT)
    # Plain text, or ciphertext when `is_encrypted` (the server never reads it then).
    content = models.TextField(blank=True, default="")

    reply_to = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="replies"
    )

    # A post shared into the chat (kind POST). Shown as a post card; who may
    # see it is checked again when the card is read.
    shared_post = models.ForeignKey(
        "posts.Post", on_delete=models.SET_NULL, null=True, blank=True, related_name="chat_shares"
    )

    # Client-generated idempotency key: a retry with the same key returns the
    # message that was already saved instead of creating a second one.
    client_msg_id = models.UUIDField(null=True, blank=True, db_index=True)

    # ---- Room for end-to-end encryption (not used yet) ------------------
    # When True, `content` holds ciphertext and `encryption` the envelope the
    # clients need (algorithm, key ids, per-device wrapped keys, iv, ...).
    is_encrypted = models.BooleanField(default=False)
    encryption = models.JSONField(null=True, blank=True)

    # Attachments live in the media app (role=ATTACHMENT), like post media.
    media = GenericRelation("media.Media", related_query_name="messages")

    is_pinned = models.BooleanField(default=False)
    pinned_at = models.DateTimeField(null=True, blank=True)
    pinned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    deleted_at = models.DateTimeField(null=True, blank=True)
    deleted_mode = models.CharField(
        max_length=16,
        choices=MessageDeleteMode.choices,
        default=MessageDeleteMode.NONE,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    edited_at = models.DateTimeField(null=True, blank=True)

    if TYPE_CHECKING:
        statuses: RelatedManager["MessageStatus"]
        reactions: RelatedManager["MessageReaction"]

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            # Message history ("get messages for a chat ordered by created_at")
            # is the hottest query in the system.
            models.Index(fields=["chat", "created_at"]),
            # Unread-count watermarks per participant.
            models.Index(fields=["sender", "created_at"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["sender", "client_msg_id"],
                condition=Q(client_msg_id__isnull=False),
                name="uniq_message_sender_client_msg_id",
            ),
        ]

    @property
    def is_deleted_for_everyone(self) -> bool:
        return self.deleted_mode == MessageDeleteMode.FOR_EVERYONE

    def __str__(self):
        return f"Message {self.id} from {self.sender.username if self.sender else 'deleted user'} in {self.chat}"


class MessageStatus(models.Model):
    """Per-recipient receipt. Created as SENT when the message is sent and
    moved forward (DELIVERED -> SEEN) by ReceiptService."""

    class Status(models.TextChoices):
        SENT = "sent", "Sent"
        DELIVERED = "delivered", "Delivered"
        SEEN = "seen", "Seen"

    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name="statuses")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.SENT)
    delivered_at = models.DateTimeField(null=True, blank=True)
    seen_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("message", "user")
        indexes = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["message", "status"]),
        ]
