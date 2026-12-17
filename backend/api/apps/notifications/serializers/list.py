"""The one shape of a notification: REST list items AND socket payloads.

Reads only what NotificationRepository.for_recipient() preloads
(actors, actor_total, target), so a page costs a fixed number of queries.
Disabled/deleted actors come out as "Unavailable account" (UserMinimalSerializer).
"""
from __future__ import annotations

from typing import Any

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.accounts.serializers.user.profile import UserMinimalSerializer
from apps.notifications.models import Notification
from apps.notifications.services.verbs import render_message

# How many actors to send with each notice (avatars stack in the UI).
ACTOR_PREVIEW = 3


class NotificationTargetSerializer(serializers.Serializer):
    """What the notification is about. The frontend builds the link from it."""

    type = serializers.ChoiceField(choices=["post", "comment", "club", "user", "other"])
    id = serializers.CharField(allow_null=True)
    preview = serializers.CharField(allow_null=True, required=False)
    post_id = serializers.CharField(allow_null=True, required=False)
    kind = serializers.CharField(allow_null=True, required=False)
    slug = serializers.CharField(allow_null=True, required=False)
    name = serializers.CharField(allow_null=True, required=False)
    username = serializers.CharField(allow_null=True, required=False)
    club = serializers.DictField(allow_null=True, required=False)


def _club_ref(club: Any) -> dict[str, Any] | None:
    if club is None:
        return None
    return {"id": club.pk, "slug": club.slug, "name": club.name}


def _short(text: str | None, limit: int = 120) -> str | None:
    if not text:
        return None
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def describe_target(target: Any) -> dict[str, Any] | None:
    """A small, link-ready description of any supported target."""
    if target is None:
        return None
    from apps.accounts.models import User
    from apps.accounts.serializers.user.unavailable import is_unavailable
    from apps.clubs.models import Club
    from apps.interactions.models import Comment
    from apps.posts.models import Post

    if isinstance(target, Post):
        return {
            "type": "post",
            "id": str(target.pk),
            "kind": target.kind,
            "preview": _short(target.content),
            # The author's username builds the post link (/@/<username>/posts/<id>).
            "username": None if is_unavailable(target.author) else target.author.username,
            "club": _club_ref(target.club) if target.club_id else None,
        }
    if isinstance(target, Comment):
        return {
            "type": "comment",
            "id": str(target.pk),
            "post_id": str(target.object_id),
            "preview": _short(target.content),
        }
    if isinstance(target, Club):
        return {"type": "club", "id": str(target.pk), "slug": target.slug, "name": target.name}
    if isinstance(target, User):
        if is_unavailable(target):
            return {"type": "user", "id": None, "username": None}
        return {"type": "user", "id": str(target.pk), "username": target.username}
    return {"type": "other", "id": None}


@extend_schema_field(NotificationTargetSerializer(allow_null=True))
class NotificationTargetField(serializers.Field):
    def to_representation(self, value: Any) -> Any:
        return describe_target(value)


class NotificationSerializer(serializers.ModelSerializer):
    id = serializers.CharField(read_only=True)
    message = serializers.SerializerMethodField()
    actors = serializers.SerializerMethodField()
    actor_count = serializers.SerializerMethodField()
    target = NotificationTargetField(read_only=True)

    class Meta:
        model = Notification
        fields = [
            "id", "verb", "message", "description",
            "is_read", "is_seen", "read_at", "seen_at",
            "actors", "actor_count", "target",
            "created_at", "updated_at",
        ]
        read_only_fields = fields

    # Prefetched by the repository; `.all()` reads the cache.
    def _actor_users(self, obj: Notification) -> list[Any]:
        return [na.actor for na in obj.actors.all()]

    def get_actor_count(self, obj: Notification) -> int:
        total = getattr(obj, "actor_total", None)
        return total if total is not None else len(self._actor_users(obj))

    def get_message(self, obj: Notification) -> str:
        users = self._actor_users(obj)
        return render_message(obj.verb, obj.description, users, self.get_actor_count(obj))

    @extend_schema_field(UserMinimalSerializer(many=True))
    def get_actors(self, obj: Notification) -> list[dict[str, Any]]:
        """Newest first, at most ACTOR_PREVIEW. Same shape as UserMinimal."""
        users = self._actor_users(obj)[:ACTOR_PREVIEW]
        return UserMinimalSerializer(users, many=True, context=self.context).data
