"""Serializers for chats and messages.

Viewer-specific fields (has_user_seen, my chat state, read-receipt masking)
read the viewer from ``context["viewer"]`` or ``context["request"].user``.
Socket broadcasts are serialized without a viewer: those fields fall back to
neutral values and the client fills them in (it knows who it is).
"""
from __future__ import annotations

from typing import Any, Optional

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.accounts.models import User
from apps.accounts.serializers.user.profile import UserMinimalSerializer
from apps.accounts.serializers.user.unavailable import UnavailableUserMixin, serialize_user
from apps.realtime.models import Chat, ChatParticipant, Message, MessageStatus
from apps.realtime.policies import read_receipts_enabled


def viewer_of(context: dict) -> Optional[User]:
    viewer = context.get("viewer")
    if viewer is None and context.get("request") is not None:
        viewer = getattr(context["request"], "user", None)
    if viewer is None or not getattr(viewer, "is_authenticated", False):
        return None
    return viewer


# ---------------------------------------------------------------------- #
# Small building blocks
# ---------------------------------------------------------------------- #
class ChatUserSerializer(UnavailableUserMixin, serializers.ModelSerializer):
    """Lightweight user for chat payloads (no follow lookups). A disabled or
    deleted user is "Unavailable account" with is_unavailable true."""

    id = serializers.UUIDField(read_only=True, allow_null=True)
    username = serializers.CharField(read_only=True, allow_null=True)
    avatar = serializers.SerializerMethodField()
    is_unavailable = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "name", "avatar", "status", "is_unavailable"]

    def get_is_unavailable(self, obj: User) -> bool:
        return False

    def get_avatar(self, obj: User):
        from apps.media.selectors import current_media_url
        return current_media_url(obj, "avatar") or obj.avatar


class ChatParticipentSerialier(serializers.ModelSerializer):
    user = UserMinimalSerializer()

    class Meta:
        model = ChatParticipant
        fields = ["id", "user", "status", "is_admin", "is_owner", "joined_at", "left_at"]
        read_only_fields = fields


class MessageMediaSerializer(serializers.Serializer):
    id = serializers.CharField()
    url = serializers.SerializerMethodField()
    status = serializers.CharField()
    mime_type = serializers.CharField()
    original_file_name = serializers.CharField()
    bytes = serializers.IntegerField(allow_null=True)
    width = serializers.IntegerField(allow_null=True)
    height = serializers.IntegerField(allow_null=True)
    duration = serializers.FloatField(allow_null=True)
    position = serializers.IntegerField()

    def get_url(self, obj) -> Optional[str]:
        return obj.delivery_url


class MessageStatusSerializer(serializers.ModelSerializer):
    user = ChatUserSerializer()

    class Meta:
        model = MessageStatus
        fields = ["id", "message", "user", "status", "seen_at"]
        read_only_fields = fields


class _SenderMixin:
    """`sender` is always an object; a deleted sender (NULL) is the placeholder."""

    @extend_schema_field(ChatUserSerializer)
    def get_sender(self, obj: Message) -> dict:
        return serialize_user(ChatUserSerializer, obj.sender, self.context)  # type: ignore[attr-defined]


class ReplyPreviewSerializer(_SenderMixin, serializers.ModelSerializer):
    sender = serializers.SerializerMethodField()
    is_deleted = serializers.SerializerMethodField()
    content = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = ["id", "kind", "sender", "content", "is_deleted", "is_encrypted", "created_at"]

    def get_is_deleted(self, obj: Message) -> bool:
        return obj.is_deleted_for_everyone

    def get_content(self, obj: Message) -> str:
        return "" if obj.is_deleted_for_everyone else obj.content


# ---------------------------------------------------------------------- #
# Message
# ---------------------------------------------------------------------- #
class MessageSerializer(_SenderMixin, serializers.ModelSerializer):
    sender = serializers.SerializerMethodField()
    reply_to = ReplyPreviewSerializer(allow_null=True)
    content = serializers.SerializerMethodField()
    encryption = serializers.SerializerMethodField()
    is_deleted = serializers.SerializerMethodField()
    media = serializers.SerializerMethodField()
    reactions = serializers.SerializerMethodField()
    statuses = serializers.SerializerMethodField()
    has_user_seen = serializers.SerializerMethodField()
    pinned_by = ChatUserSerializer(allow_null=True)
    shared_post = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = [
            "id", "chat", "client_msg_id", "kind", "sender", "content", "reply_to", "shared_post",
            "created_at", "edited_at", "is_deleted", "deleted_mode",
            "is_pinned", "pinned_at", "pinned_by",
            "is_encrypted", "encryption",
            "media", "reactions", "statuses", "has_user_seen",
        ]
        read_only_fields = fields

    # ---- shared post ---------------------------------------------------
    def get_shared_post(self, obj: Message) -> dict | None:
        """The shared post as a small card, or {"unavailable": true} when the
        reader can't see it (deleted, private account, private club)."""
        if not obj.shared_post_id:
            return None
        from apps.posts.serializer.embed import embed_post
        return embed_post(obj.shared_post, self.context)

    # ---- content -------------------------------------------------------
    def get_is_deleted(self, obj: Message) -> bool:
        return obj.is_deleted_for_everyone

    def get_content(self, obj: Message) -> str:
        return "" if obj.is_deleted_for_everyone else obj.content

    def get_encryption(self, obj: Message):
        return None if obj.is_deleted_for_everyone else obj.encryption

    def get_media(self, obj: Message):
        if obj.is_deleted_for_everyone:
            return []
        return MessageMediaSerializer(obj.media.all(), many=True).data

    def get_reactions(self, obj: Message) -> list[dict[str, Any]]:
        """[{emoji, count, users: [{id, username}]}] in first-used order."""
        if obj.is_deleted_for_everyone:
            return []
        groups: dict[str, dict[str, Any]] = {}
        for r in obj.reactions.all():
            g = groups.setdefault(r.emoji, {"emoji": r.emoji, "count": 0, "users": []})
            g["count"] += 1
            g["users"].append({"id": str(r.user_id), "username": r.user.username})
        return list(groups.values())

    # ---- receipts ------------------------------------------------------
    def get_statuses(self, obj: Message) -> list[dict[str, Any]]:
        """Receipts of everyone except the sender. A SEEN receipt is shown as
        SENT when the reader or the viewer has read receipts turned off."""
        viewer = viewer_of(self.context)
        viewer_allows = read_receipts_enabled(viewer) if viewer else True
        out = []
        for s in obj.statuses.all():
            if s.user_id == obj.sender_id:
                continue
            data = MessageStatusSerializer(s).data
            if s.status == MessageStatus.Status.SEEN and not (viewer_allows and read_receipts_enabled(s.user)):
                if not (viewer and s.user_id == viewer.id):  # my own receipt is always true for me
                    data["status"] = MessageStatus.Status.SENT.value
                    data["seen_at"] = None
            out.append(data)
        return out

    def get_has_user_seen(self, obj: Message) -> bool:
        viewer = viewer_of(self.context)
        if viewer is None:
            return False
        if obj.sender_id == viewer.id:
            return True
        return any(
            s.user_id == viewer.id and s.status == MessageStatus.Status.SEEN for s in obj.statuses.all()
        )


class SeenBySerializer(serializers.Serializer):
    user = ChatUserSerializer()
    seen_at = serializers.DateTimeField()


# ---------------------------------------------------------------------- #
# Chat
# ---------------------------------------------------------------------- #
class ChatSerializer(serializers.ModelSerializer):
    participants = ChatParticipentSerialier(many=True)
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()
    me = serializers.SerializerMethodField()

    class Meta:
        model = Chat
        fields = [
            "id", "type", "name", "participants", "created_at", "last_message_at",
            "last_message", "unread_count", "me",
        ]
        read_only_fields = fields

    def get_last_message(self, obj: Chat):
        # The service attaches `_last_message` in bulk for lists; fall back to a query.
        if hasattr(obj, "_last_message"):
            msg = obj._last_message
        else:
            from apps.realtime.repositories import MessageRepository
            msg = MessageRepository().get_queryset().filter(chat_id=obj.id).order_by("-created_at").first()
        return MessageSerializer(msg, context=self.context).data if msg else None

    def get_unread_count(self, obj: Chat) -> int:
        return int(getattr(obj, "unread_count", 0) or 0)

    def get_me(self, obj: Chat) -> Optional[dict[str, Any]]:
        viewer = viewer_of(self.context)
        if viewer is None:
            return None
        me = next((p for p in obj.participants.all() if p.user_id == viewer.id), None)
        if me is None:
            return None
        return {
            "status": me.status,
            "is_admin": me.is_admin,
            "is_owner": me.is_owner,
            "is_pinned": me.is_pinned,
            "is_muted": me.is_currently_muted,
            "muted_until": me.muted_until,
            "is_archived": me.is_archived,
            "marked_unread": me.marked_unread,
            "last_read_at": me.last_read_at,
            "cleared_at": me.cleared_at,
        }


# Kept for old imports.
ChatDetailSerializer = ChatSerializer


# ---------------------------------------------------------------------- #
# Inputs
# ---------------------------------------------------------------------- #
class ChatAcceptSerializer(serializers.Serializer):
    chat_id = serializers.UUIDField()


class ReceiptSerializer(serializers.Serializer):
    message_id = serializers.UUIDField(required=False, allow_null=True)


class MessageSendSerializer(serializers.Serializer):
    """JSON or multipart. Multipart: repeat `files` for several files."""

    content = serializers.CharField(max_length=5000, required=False, allow_blank=True, default="")
    reply_to = serializers.UUIDField(required=False, allow_null=True)
    client_msg_id = serializers.UUIDField(required=False, allow_null=True)
    files = serializers.ListField(child=serializers.FileField(), required=False, default=list)
    media_ids = serializers.ListField(child=serializers.UUIDField(), required=False, default=list)
    is_encrypted = serializers.BooleanField(required=False, default=False)
    encryption = serializers.JSONField(required=False, allow_null=True, default=None)

    def validate(self, attrs):
        if not (attrs.get("content") or "").strip() and not attrs.get("files") and not attrs.get("media_ids"):
            raise serializers.ValidationError("A message needs text or at least one file.")
        if len(attrs.get("files") or []) + len(attrs.get("media_ids") or []) > 10:
            raise serializers.ValidationError("You can attach up to 10 files.")
        return attrs


class MessageEditSerializer(serializers.Serializer):
    content = serializers.CharField(max_length=5000)
    encryption = serializers.JSONField(required=False, allow_null=True, default=None)


class ReactionSerializer(serializers.Serializer):
    """`emoji` to add or remove. On DELETE, a missing emoji clears all of mine."""

    emoji = serializers.CharField(max_length=32, required=False, allow_blank=True, allow_null=True)


class MessageDeleteSerializer(serializers.Serializer):
    for_everyone = serializers.BooleanField(required=False, default=False)


class PinSerializer(serializers.Serializer):
    pinned = serializers.BooleanField(default=True)


class FlagSerializer(serializers.Serializer):
    value = serializers.BooleanField(default=True)


class MuteSerializer(serializers.Serializer):
    """{"hours": 8} mutes for 8 hours; {"hours": null} until turned back on;
    {"muted": false} unmutes."""

    muted = serializers.BooleanField(required=False, default=True)
    hours = serializers.IntegerField(required=False, allow_null=True, default=None, min_value=1, max_value=24 * 365)


class ChatCreateSerializer(serializers.Serializer):
    participant_id = serializers.UUIDField()  # for starting a DM


class ChatStartSerializer(serializers.Serializer):
    participant_ids = serializers.ListField(child=serializers.UUIDField(), min_length=1)
    content = serializers.CharField(max_length=5000)
    name = serializers.CharField(max_length=100, required=False, allow_blank=True)


class GroupChatCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    participant_ids = serializers.ListField(child=serializers.UUIDField(), min_length=1)
