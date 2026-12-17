"""Per-post analytics from the raw daily view rows (rollups come later)."""
from __future__ import annotations

from datetime import timedelta
from typing import Any

from django.db.models import Count, Sum
from django.utils import timezone

from apps.posts.models import Post, PostViewDaily
from apps.posts.services.post_service import PostService


class PostAnalyticsService(PostService):

    def for_post(self, post: Post, *, days: int = 30) -> dict[str, Any]:
        self.authorize(self.policy_for(post).can_view_analytics())
        rows = PostViewDaily.objects.filter(post=post)
        totals = rows.aggregate(views=Sum("views"), unique=Count("viewer", distinct=True))
        follower = rows.filter(is_follower=True).aggregate(v=Sum("views"))["v"] or 0
        by_source: dict[str, int] = {}
        for sources in rows.values_list("sources", flat=True):
            for name, n in (sources or {}).items():
                by_source[name] = by_source.get(name, 0) + int(n)
        since = timezone.localdate() - timedelta(days=days - 1)
        per_day = (rows.filter(day__gte=since).values("day")
                   .annotate(views=Sum("views"), unique_viewers=Count("viewer", distinct=True)).order_by("day"))
        stats = getattr(post, "stats", None)
        views = totals["views"] or 0
        return {
            "views": views,
            "unique_viewers": totals["unique"] or 0,
            "follower_views": follower,
            "non_follower_views": views - follower,
            "by_source": by_source,
            "days": list(per_day),
            "likes": getattr(stats, "like_count", 0),
            "replies": getattr(stats, "reply_count", 0),
            "quotes": getattr(stats, "quote_count", 0),
            "reposts": getattr(stats, "repost_count", 0),
            "shares": getattr(stats, "share_count", 0),
        }
