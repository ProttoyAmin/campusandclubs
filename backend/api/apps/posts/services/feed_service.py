"""Home feed and trending, moved out of the old views.py."""
from __future__ import annotations

from datetime import timedelta

from django.db.models import ExpressionWrapper, F, IntegerField, Q, QuerySet
from django.utils import timezone

from apps.posts.models import Post, PostKind
from apps.posts.services.post_service import PostService


class FeedService(PostService):

    def _blocked_ids(self, user) -> set:
        from apps.connections.models import Block
        return set(Block.objects.filter(blocker=user).values_list("blocked_id", flat=True)) | set(
            Block.objects.filter(blocked=user).values_list("blocker_id", flat=True))

    def home(self, *, search: str | None = None) -> QuerySet[Post]:
        """Top-level posts (no replies) from: me, people I follow, public
        profiles, and clubs I belong to. Never from blocked users, never club
        posts from clubs I can't see."""
        from apps.clubs.models import Membership, Visibility
        from apps.connections.models import Follow

        user = self.require_actor()
        following = Follow.objects.filter(follower=user, status="accepted").values("following_id")
        my_clubs = Membership.objects.filter(user=user, left_at__isnull=True).values("club_id")

        personal = Q(club__isnull=True) & (
            Q(author=user) | Q(author__in=following) | Q(author__is_private=False))
        clubs = Q(club__in=my_clubs) | Q(club__privacy=Visibility.PUBLIC, author__in=following)

        qs = (self.repository.get_queryset()
              .exclude(kind=PostKind.REPLY)
              .filter(personal | clubs)
              .exclude(author_id__in=self._blocked_ids(user))
              .order_by("-created_at"))
        if search:
            qs = qs.filter(content__icontains=search)
        return self.repository.cards(qs)

    def trending(self, *, hours: int = 24, limit: int = 50) -> QuerySet[Post]:
        """Public top-level posts from the last `hours`, by engagement."""
        from apps.clubs.models import Visibility

        since = timezone.now() - timedelta(hours=hours)
        score = ExpressionWrapper(
            F("stats__like_count") + 2 * F("stats__reply_count") + 3 * F("stats__repost_count")
            + 3 * F("stats__quote_count") + 2 * F("stats__share_count"),
            output_field=IntegerField(),
        )
        qs = (self.repository.get_queryset()
              .filter(kind__in=[PostKind.POST, PostKind.QUOTE], created_at__gte=since)
              .filter(Q(club__isnull=True, author__is_private=False) | Q(club__privacy=Visibility.PUBLIC))
              .annotate(score=score)
              .order_by(F("score").desc(nulls_last=True), "-created_at"))
        if self.user.is_authenticated:
            qs = qs.exclude(author_id__in=self._blocked_ids(self.user))
        return self.repository.cards(qs)[:limit]
