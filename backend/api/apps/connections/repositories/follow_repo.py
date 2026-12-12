"""Follow rows: queries only. Rules live in ConnectionPolicy, side effects
(notifications) in the services."""
from __future__ import annotations

from typing import Any, Optional

from django.db.models import OuterRef, QuerySet, Subquery

from apps.accounts.models import User
from core.repositories import BaseRepository

from ..models import Follow, FollowStatus


class FollowRepository(BaseRepository[Follow]):
    model = Follow

    # ---- one pair ------------------------------------------------------

    def between(self, follower: User, following: User) -> Optional[Follow]:
        """follower → following, any status."""
        return self.get_queryset().filter(follower=follower, following=following).first()

    def create_follow(self, follower: User, following: User, status: str) -> Follow:
        return self.create(follower=follower, following=following, status=status)

    def accept(self, follow: Follow) -> Follow:
        follow.status = FollowStatus.ACCEPTED
        follow.save(update_fields=["status", "updated_at"])
        return follow

    def pairs_between(self, a: User, b: User) -> QuerySet[Follow]:
        """Both directions."""
        from django.db.models import Q
        return self.get_queryset().filter(
            Q(follower=a, following=b) | Q(follower=b, following=a)
        )

    # ---- people lists (User querysets, newest follow first) ------------

    def _people(self, ids_qs: QuerySet, date_qs: QuerySet, search: str | None) -> QuerySet[User]:
        users = (
            User.objects.filter(pk__in=ids_qs, deactivated_at__isnull=True, is_active=True)
            .annotate(connected_at=Subquery(date_qs.values("created_at")[:1]))
            .order_by("-connected_at")
        )
        if search:
            from django.db.models import Q
            users = users.filter(Q(username__icontains=search) | Q(name__icontains=search))
        return users

    def followers_of(self, user: User, search: str | None = None) -> QuerySet[User]:
        rows = self.get_queryset().filter(following=user, status=FollowStatus.ACCEPTED)
        dated = rows.filter(follower=OuterRef("pk"))
        return self._people(rows.values("follower_id"), dated, search)

    def following_of(self, user: User, search: str | None = None) -> QuerySet[User]:
        rows = self.get_queryset().filter(follower=user, status=FollowStatus.ACCEPTED)
        dated = rows.filter(following=OuterRef("pk"))
        return self._people(rows.values("following_id"), dated, search)

    def following_ids(self, user: User) -> QuerySet:
        return self.get_queryset().filter(follower=user).values("following_id")

    # ---- requests (Follow rows, newest first) --------------------------

    def received_requests(self, user: User) -> QuerySet[Follow]:
        return (
            self.get_queryset()
            .filter(following=user, status=FollowStatus.PENDING, follower__deactivated_at__isnull=True)
            .select_related("follower")
            .order_by("-created_at")
        )

    def sent_requests(self, user: User) -> QuerySet[Follow]:
        return (
            self.get_queryset()
            .filter(follower=user, status=FollowStatus.PENDING, following__deactivated_at__isnull=True)
            .select_related("following")
            .order_by("-created_at")
        )

    def received_request_count(self, user: User) -> int:
        return self.received_requests(user).count()

    def all_received_requests(self, user: User) -> QuerySet[Follow]:
        return self.get_queryset().filter(following=user, status=FollowStatus.PENDING)

    # ---- discovery -----------------------------------------------------

    def mutual_followers(self, viewer: User, target: User) -> QuerySet[User]:
        """People who follow `target` and whom the viewer follows."""
        mine = self.get_queryset().filter(follower=viewer, status=FollowStatus.ACCEPTED).values("following_id")
        return self.followers_of(target).filter(pk__in=mine)

    def suggestions(self, viewer: User, exclude_ids: Any) -> QuerySet[User]:
        """Followed by people you follow; then anyone public and searchable."""
        from django.db.models import Count, Q
        mine = self.get_queryset().filter(follower=viewer, status=FollowStatus.ACCEPTED).values("following_id")
        return (
            User.objects.filter(is_active=True, deactivated_at__isnull=True)
            .exclude(pk=viewer.pk)
            .exclude(pk__in=exclude_ids)
            .exclude(preferences__show_in_search=False)
            .annotate(
                via=Count(
                    "follower_set",
                    filter=Q(follower_set__follower_id__in=mine, follower_set__status=FollowStatus.ACCEPTED),
                    distinct=True,
                ),
                popularity=Count(
                    "follower_set", filter=Q(follower_set__status=FollowStatus.ACCEPTED), distinct=True
                ),
            )
            .order_by("-via", "-popularity", "-created_at")
        )
