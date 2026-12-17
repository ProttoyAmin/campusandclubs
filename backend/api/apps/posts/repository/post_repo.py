from __future__ import annotations

from typing import Any, Iterable

from django.db.models import Prefetch, Q, QuerySet

from apps.posts.models import Post, PostKind
from core.repositories import BaseRepository


def _media_prefetch() -> Prefetch:
    from apps.media.models import Media
    return Prefetch("media", queryset=Media.objects.order_by("position", "uploaded_at"))


class PostRepository(BaseRepository[Post]):
    """Live (not deleted) posts. `cards()` loads everything a post card reads
    in a fixed number of queries per page."""

    model = Post

    def get_queryset(self) -> QuerySet[Post]:
        # A repost disappears with the post it re-shares.
        return super().get_queryset().filter(deleted_at__isnull=True).exclude(
            kind=PostKind.REPOST, repost_of__deleted_at__isnull=False)

    def all_rows(self) -> QuerySet[Post]:
        """Deleted posts included (thread tombstones, moderation)."""
        return Post.objects.all()

    # ---- loading for cards -------------------------------------------

    def cards(self, qs: QuerySet[Post] | None = None) -> QuerySet[Post]:
        """Author, club, stats, the quoted/reposted post (with its own author,
        club, stats and media) and media, all preloaded."""
        qs = self.get_queryset() if qs is None else qs
        return qs.select_related(
            "author", "author__preferences", "club", "unit", "stats",
            "quote_of", "quote_of__author", "quote_of__author__preferences", "quote_of__club", "quote_of__stats",
            "repost_of", "repost_of__author", "repost_of__author__preferences", "repost_of__club",
            "repost_of__stats",
            "repost_of__quote_of", "repost_of__quote_of__author",
            "reply_to__author",
        ).prefetch_related(
            _media_prefetch(),
            Prefetch("quote_of__media", queryset=_media_prefetch().queryset),
            Prefetch("repost_of__media", queryset=_media_prefetch().queryset),
        )

    def get_card(self, pk: Any, *, include_deleted: bool = False) -> Post | None:
        qs = self.all_rows() if include_deleted else self.get_queryset()
        return self.cards(qs).filter(pk=pk).first()

    # ---- lists ---------------------------------------------------------

    def roots_by(self, author: Any) -> QuerySet[Post]:
        """A profile's posts tab: personal posts, quotes and reposts (no replies)."""
        return self.get_queryset().filter(author=author, club__isnull=True).exclude(kind=PostKind.REPLY)

    def replies_by(self, author: Any) -> QuerySet[Post]:
        return self.get_queryset().filter(author=author, kind=PostKind.REPLY)

    def club_roots(self, club: Any) -> QuerySet[Post]:
        """A club's feed: its top-level posts only, pinned first."""
        return self.get_queryset().filter(club=club).exclude(kind=PostKind.REPLY).order_by("-is_pinned", "-created_at")

    def direct_replies(self, post: Post) -> QuerySet[Post]:
        """Replies to `post`, oldest first (deleted ones kept as tombstones
        when they still have replies of their own)."""
        return self.all_rows().filter(reply_to=post).filter(
            Q(is_deleted=False) | Q(replies__isnull=False)).distinct().order_by("created_at")

    def ancestors(self, post: Post, limit: int = 50) -> list[Post]:
        """The chain from the root down to `post`'s parent (deleted ones included)."""
        chain: list[Post] = []
        parent_id = post.reply_to_id
        while parent_id and len(chain) < limit:
            parent = self.cards(self.all_rows()).filter(pk=parent_id).first()
            if parent is None:
                break
            chain.append(parent)
            parent_id = parent.reply_to_id
        return list(reversed(chain))

    def user_repost(self, user: Any, post: Post) -> Post | None:
        return self.get_queryset().filter(author=user, kind=PostKind.REPOST, repost_of=post).first()

    # ---- viewer state ------------------------------------------------

    @staticmethod
    def target_ids(posts: Iterable[Post]) -> list[Any]:
        """Ids whose like/repost state a page shows: each post and, for a
        repost, the post it re-shares (that's what the buttons act on)."""
        ids = []
        for p in posts:
            ids.append(p.pk)
            if p.repost_of_id:
                ids.append(p.repost_of_id)
            if p.quote_of_id:
                ids.append(p.quote_of_id)
        return ids

    def liked_ids(self, user: Any, post_ids: list[Any]) -> set[str]:
        from django.contrib.contenttypes.models import ContentType
        from apps.interactions.models import Like
        if not post_ids or user is None:
            return set()
        ct = ContentType.objects.get_for_model(Post)
        return {str(i) for i in Like.objects.filter(
            user=user, content_type=ct, object_id__in=post_ids).values_list("object_id", flat=True)}

    def reposted_ids(self, user: Any, post_ids: list[Any]) -> set[str]:
        if not post_ids or user is None:
            return set()
        return {str(i) for i in self.get_queryset().filter(
            author=user, kind=PostKind.REPOST, repost_of__in=post_ids).values_list("repost_of_id", flat=True)}

    def author_roles(self, posts: Iterable[Post]) -> dict[tuple[Any, Any], list[str]]:
        """(club_id, author_id) -> role names, one query for a page."""
        from apps.clubs.models import Membership
        pairs = {(p.club_id, p.author_id) for p in posts if p.club_id and p.author_id}
        if not pairs:
            return {}
        clubs = {c for c, _ in pairs}
        users = {u for _, u in pairs}
        out: dict[tuple[Any, Any], list[str]] = {}
        for m in Membership.objects.filter(
                club_id__in=clubs, user_id__in=users, left_at__isnull=True).prefetch_related("roles"):
            if (m.club_id, m.user_id) in pairs:
                out[(m.club_id, m.user_id)] = list(m.role_names)
        return out

    def soft_delete(self, instance: Post) -> None:
        return instance.soft_delete()
