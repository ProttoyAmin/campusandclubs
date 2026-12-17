"""Reading a conversation: the ancestors, the post, and its replies with
two levels shown inline (deeper levels load from their own thread view)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from django.db.models import Q

from apps.posts.models import Post
from apps.posts.repository import PostRepository
from apps.posts.services.post_service import PostService

#: Replies shown under each direct reply before "Show more replies".
INLINE_CHILDREN = 2


@dataclass
class ReplyNode:
    post: Post
    children: list[Post] = field(default_factory=list)


@dataclass
class Thread:
    ancestors: list[Post]
    post: Post
    replies: list[ReplyNode]
    page: Any = None


class ThreadService(PostService):
    repository_class = PostRepository

    def thread(self, post_id: Any, request: Any = None) -> Thread:
        from core.pagination import StandardResultsSetPagination

        post = self.get_visible(post_id, include_deleted=True)
        if post.is_deleted and post.root_id:
            # A deleted reply: its thread is still readable if the root is.
            self.ensure_can_view(post.root)
        ancestors = self.repository.ancestors(post)

        replies_qs = self.repository.cards(self.repository.direct_replies(post))
        paginator = StandardResultsSetPagination()
        page = paginator.paginate_queryset(replies_qs, request) if request is not None else list(replies_qs[:20])

        children = self._children_of([r.pk for r in page])
        nodes = [ReplyNode(r, children.get(r.pk, [])) for r in page]
        return Thread(ancestors=ancestors, post=post, replies=nodes, page=paginator if request is not None else None)

    def _children_of(self, parent_ids: list[Any]) -> dict[Any, list[Post]]:
        """The first INLINE_CHILDREN replies of each parent, in one query."""
        if not parent_ids:
            return {}
        from django.db.models import F, Window
        from django.db.models.functions import RowNumber

        ranked = (
            self.repository.all_rows()
            .filter(reply_to__in=parent_ids)
            .filter(Q(is_deleted=False) | Q(replies__isnull=False))
            .annotate(rank=Window(RowNumber(), partition_by=[F("reply_to")], order_by=F("created_at").asc()))
        )
        ids = [pk for pk, rank in ranked.values_list("pk", "rank") if rank <= INLINE_CHILDREN]
        out: dict[Any, list[Post]] = {}
        for child in self.repository.cards(self.repository.all_rows().filter(pk__in=ids)).order_by("created_at"):
            out.setdefault(child.reply_to_id, []).append(child)
        return out
