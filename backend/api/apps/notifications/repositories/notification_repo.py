"""Queries for notifications. No side effects here (see services/)."""
from __future__ import annotations

from typing import Any, Iterable

from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.prefetch import GenericPrefetch
from django.db.models import Count, Prefetch, Q, QuerySet
from django.utils import timezone

from apps.notifications.models import Notification, NotificationActor
from core.repositories import BaseRepository


def _target_querysets() -> list[QuerySet]:
    """Every model a notification can point at, so a page loads targets in
    one query per type instead of one per row."""
    from apps.accounts.models import User
    from apps.clubs.models import Club
    from apps.interactions.models import Comment
    from apps.posts.models import Post

    return [
        Post.objects.select_related("author", "club"),
        Comment.objects.select_related("author"),
        Club.objects.all(),
        User.objects.all(),
    ]


class NotificationRepository(BaseRepository[Notification]):
    model = Notification

    # ---- reads ---------------------------------------------------------

    def for_recipient(self, user: Any, *, verb: str | None = None, unread: bool | None = None) -> QuerySet[Notification]:
        """A user's notifications, newest activity first, with everything the
        list serializer reads already loaded (fixed query count per page)."""
        qs = self.filter(recipient=user)
        if verb:
            qs = qs.filter(verb=verb)
        if unread is True:
            qs = qs.filter(is_read=False)
        elif unread is False:
            qs = qs.filter(is_read=True)
        return (
            qs.select_related("target_ct")
            .annotate(actor_total=Count("actors", distinct=True))
            .prefetch_related(
                Prefetch(
                    "actors",
                    queryset=NotificationActor.objects.select_related("actor").order_by("-created_at"),
                ),
                GenericPrefetch("target", _target_querysets()),
            )
            .order_by("-updated_at")
        )

    def get_for_recipient(self, user: Any, notification_id: Any) -> Notification | None:
        return self.for_recipient(user).filter(pk=notification_id).first()

    def counts(self, user: Any) -> dict[str, int]:
        """Badge numbers for a user (a User or its id)."""
        from apps.notifications.models.enums import NotificationVerb

        return self.filter(recipient_id=getattr(user, "pk", user)).aggregate(
            total=Count("id"),
            unread=Count("id", filter=Q(is_read=False)),
            unseen=Count("id", filter=Q(is_seen=False)),
            follow_requests=Count("id", filter=Q(verb=NotificationVerb.FOLLOW_REQUEST, is_read=False)),
        )

    def find_open(self, *, recipient_id: Any, verb: str, target_ct: ContentType | None, target_id: Any) -> Notification | None:
        """The unread notice a new actor can join (aggregation)."""
        return (
            self.filter(
                recipient_id=recipient_id,
                verb=verb,
                target_ct=target_ct,
                target_id=None if target_id is None else str(target_id),
                is_read=False,
            )
            .order_by("-updated_at")
            .first()
        )

    def find_with_actor(self, *, recipient_id: Any, verb: str, target_ct: ContentType | None,
                        target_id: Any, actor_id: Any) -> QuerySet[Notification]:
        """Notices for this verb + target that this actor is part of (withdraw)."""
        qs = self.filter(
            recipient_id=recipient_id,
            verb=verb,
            target_ct=target_ct,
            target_id=None if target_id is None else str(target_id),
        )
        if actor_id is not None:
            qs = qs.filter(actors__actor_id=actor_id)
        return qs.distinct()

    # ---- writes (plain updates, no side effects) -----------------------

    def mark_read(self, user: Any, ids: Iterable[Any] | None = None) -> list[str]:
        """Mark read (and seen). `ids=None` = all. Returns the ids changed."""
        qs = self.filter(recipient=user, is_read=False)
        if ids is not None:
            qs = qs.filter(pk__in=list(ids))
        changed = [str(pk) for pk in qs.values_list("pk", flat=True)]
        if changed:
            now = timezone.now()
            self.filter(pk__in=changed).update(is_read=True, read_at=now)
            self.filter(pk__in=changed, is_seen=False).update(is_seen=True, seen_at=now)
        return changed

    def mark_unread(self, user: Any, notification_id: Any) -> bool:
        return bool(self.filter(recipient=user, pk=notification_id, is_read=True).update(is_read=False, read_at=None))

    def mark_all_seen(self, user: Any) -> int:
        return self.filter(recipient=user, is_seen=False).update(is_seen=True, seen_at=timezone.now())

    def delete_for_recipient(self, user: Any, notification_id: Any) -> bool:
        deleted, _ = self.filter(recipient=user, pk=notification_id).delete()
        return bool(deleted)
