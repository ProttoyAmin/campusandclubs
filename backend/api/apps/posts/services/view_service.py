"""
Post views (X-style impressions) from signed-in users.

    browser --post:view {items:[{id, source}]}--> socket handler
        -> ViewRecorder.record(): per viewer+post cooldown in Redis
           (SET NX EX 600), counted hits pushed to a pending list
        -> ViewRecorder.flush() (every minute, or when a handler sees the
           flush slot free): adds to PostViewDaily and PostStats.view_count

Every view counts, the author's too, except that the same person on the
same post counts at most once per COOLDOWN (re-renders, back button,
refresh spam). Simulator bots are not counted unless
POST_VIEWS_COUNT_BOTS is on (load tests).
"""
from __future__ import annotations

import json
import logging
import uuid
from collections import defaultdict
from datetime import datetime, timezone as dt_timezone
from typing import Any, Iterable

from django.conf import settings
from django.db import transaction
from django.db.models import F

from apps.posts.models import Post, PostViewDaily, ViewSource

logger = logging.getLogger(__name__)

COOLDOWN = 600           # seconds before the same viewer+post counts again
MAX_ITEMS = 50           # per socket frame
FLUSH_EVERY = 60         # seconds between opportunistic flushes
BATCH = 5000             # hits per flush
PENDING_KEY = "posts:views:pending"
FLUSH_LOCK = "posts:views:flush"
BOT_EMAIL_SUFFIX = "@bots.local"


def _redis():
    import redis
    url = getattr(settings, "POST_VIEWS_REDIS_URL", None) or (
        f"redis://{getattr(settings, 'REDIS_HOST', '127.0.0.1')}:{getattr(settings, 'REDIS_PORT', 6379)}/3")
    return redis.Redis.from_url(url, decode_responses=True)


class ViewRecorder:
    def __init__(self, client: Any = None) -> None:
        self._client = client

    @property
    def client(self):
        if self._client is None:
            self._client = _redis()
        return self._client

    # ---- record ------------------------------------------------------

    def record(self, user: Any, items: Iterable[dict[str, Any]], *, now: datetime | None = None) -> int:
        """Count what passes the cooldown; returns how many were counted.
        Ids are not checked against the database here (the flush drops
        unknown or invisible posts), so this stays two Redis calls per item."""
        if user is None or not getattr(user, "is_authenticated", False):
            return 0
        if (not getattr(settings, "POST_VIEWS_COUNT_BOTS", False)
                and (getattr(user, "email", "") or "").endswith(BOT_EMAIL_SUFFIX)):
            return 0  # set POST_VIEWS_COUNT_BOTS = True to load-test the view pipeline
        now = now or datetime.now(dt_timezone.utc)
        counted = 0
        seen: set[str] = set()
        for item in list(items)[:MAX_ITEMS]:
            post_id = _uuid(item.get("id") if isinstance(item, dict) else None)
            if post_id is None or post_id in seen:
                continue
            seen.add(post_id)
            source = item.get("source")
            source = source if source in ViewSource.values else ViewSource.OTHER
            if not self.client.set(f"posts:views:seen:{user.pk}:{post_id}", 1, nx=True, ex=COOLDOWN):
                continue
            self.client.rpush(PENDING_KEY, json.dumps(
                {"p": post_id, "u": str(user.pk), "s": source, "t": now.isoformat()}))
            counted += 1
        return counted

    def maybe_flush(self) -> int:
        """Flush if nobody did in the last FLUSH_EVERY seconds."""
        if not self.client.set(FLUSH_LOCK, 1, nx=True, ex=FLUSH_EVERY):
            return 0
        return self.flush()

    # ---- flush -------------------------------------------------------

    def flush(self, batch: int = BATCH) -> int:
        raw = self.client.lpop(PENDING_KEY, batch) or []
        if not raw:
            return 0
        hits = []
        for line in raw:
            try:
                hit = json.loads(line)
                hits.append((hit["p"], hit["u"], hit.get("s") or ViewSource.OTHER,
                             datetime.fromisoformat(hit["t"])))
            except (ValueError, KeyError, TypeError):
                continue
        try:
            return self._write(hits)
        except Exception:
            # Put them back so a database hiccup doesn't lose views.
            logger.exception("Post view flush failed; re-queueing %d hits", len(raw))
            self.client.rpush(PENDING_KEY, *raw)
            raise

    def _write(self, hits: list[tuple[str, str, str, datetime]]) -> int:
        from apps.connections.models import Follow
        from apps.posts.services import counters

        posts = {str(pk): author for pk, author in Post.objects.filter(
            pk__in={h[0] for h in hits}, is_deleted=False).values_list("pk", "author_id")}
        hits = [h for h in hits if h[0] in posts]
        if not hits:
            return 0

        # (post, viewer, day) -> [views, first, last, {source: n}]
        groups: dict[tuple[str, str, Any], list[Any]] = {}
        for post_id, viewer_id, source, at in hits:
            key = (post_id, viewer_id, at.date())
            g = groups.setdefault(key, [0, at, at, defaultdict(int)])
            g[0] += 1
            g[1] = min(g[1], at)
            g[2] = max(g[2], at)
            g[3][source] += 1

        follows = set(Follow.objects.filter(
            follower_id__in={h[1] for h in hits},
            following_id__in={a for a in posts.values() if a},
            status="accepted",
        ).values_list("follower_id", "following_id"))
        follows = {(str(a), str(b)) for a, b in follows}

        per_post: dict[str, int] = defaultdict(int)
        with transaction.atomic():
            for (post_id, viewer_id, day), (n, first, last, sources) in groups.items():
                author_id = posts[post_id]
                row, created = PostViewDaily.objects.select_for_update().get_or_create(
                    post_id=post_id, viewer_id=viewer_id, day=day,
                    defaults=dict(
                        views=n, first_seen_at=first, last_seen_at=last,
                        source=max(sources, key=sources.get), sources=dict(sources),
                        is_author=str(author_id) == viewer_id,
                        is_follower=(viewer_id, str(author_id)) in follows,
                    ),
                )
                if not created:
                    merged = dict(row.sources or {})
                    for s, c in sources.items():
                        merged[s] = merged.get(s, 0) + c
                    PostViewDaily.objects.filter(pk=row.pk).update(
                        views=F("views") + n, last_seen_at=max(row.last_seen_at, last), sources=merged)
                per_post[post_id] += n
            counters.bump_many("view_count", per_post)
        return sum(per_post.values())


def _uuid(value: Any) -> str | None:
    try:
        return str(uuid.UUID(str(value)))
    except (ValueError, TypeError, AttributeError):
        return None
