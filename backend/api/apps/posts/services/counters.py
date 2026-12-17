"""
The only place PostStats changes. Every change is one UPDATE with F(), so
two people liking at once never lose a count. Callers run these inside
their own transaction; `recount_post_stats` repairs drift.
"""
from __future__ import annotations

from typing import Any

from django.db.models import F
from django.db.models.functions import Greatest

from apps.posts.models import PostStats

FIELDS = ("reply_count", "quote_count", "repost_count", "like_count", "share_count", "view_count")


def bump(post_id: Any, field: str, delta: int = 1) -> None:
    """Add `delta` (may be negative; never goes below 0) to one counter."""
    if field not in FIELDS:
        raise ValueError(f"Unknown counter {field!r}")
    if not delta or post_id is None:
        return
    value = F(field) + delta if delta > 0 else Greatest(F(field) + delta, 0)
    if not PostStats.objects.filter(post_id=post_id).update(**{field: value}):
        # Rows made before PostStats existed (or by bulk_create): create, then add.
        PostStats.objects.get_or_create(post_id=post_id)
        PostStats.objects.filter(post_id=post_id).update(**{field: value})


def bump_many(field: str, deltas: dict[Any, int]) -> None:
    """Several posts at once (the view flush)."""
    for post_id, delta in deltas.items():
        bump(post_id, field, delta)


def recount(post_ids: Any = None) -> int:
    """Rebuild counters from source rows (all posts when `post_ids` is None)."""
    from django.contrib.contenttypes.models import ContentType
    from django.db.models import Count, Sum

    from apps.interactions.models import Like
    from apps.posts.models import Post, PostKind, PostShare, PostViewDaily

    posts = Post.objects.all() if post_ids is None else Post.objects.filter(pk__in=post_ids)
    ids = [str(pk) for pk in posts.values_list("pk", flat=True)]
    live = Post.objects.filter(is_deleted=False)

    def counts(qs, key, agg=None):
        rows = qs.values(key).annotate(n=agg or Count("pk"))
        return {str(r[key]): r["n"] or 0 for r in rows}

    ct = ContentType.objects.get_for_model(Post)
    replies = counts(live.filter(kind=PostKind.REPLY, reply_to__in=ids), "reply_to")
    quotes = counts(live.filter(kind=PostKind.QUOTE, quote_of__in=ids), "quote_of")
    reposts = counts(live.filter(kind=PostKind.REPOST, repost_of__in=ids), "repost_of")
    likes = counts(Like.objects.filter(content_type=ct, object_id__in=ids), "object_id")
    shares = counts(PostShare.objects.filter(post__in=ids), "post")
    views = counts(PostViewDaily.objects.filter(post__in=ids), "post", Sum("views"))

    for pk in ids:
        PostStats.objects.update_or_create(post_id=pk, defaults={
            "reply_count": replies.get(pk, 0), "quote_count": quotes.get(pk, 0),
            "repost_count": reposts.get(pk, 0), "like_count": likes.get(pk, 0),
            "share_count": shares.get(pk, 0), "view_count": views.get(pk, 0),
        })
    return len(ids)
