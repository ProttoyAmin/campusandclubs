from typing import Any

from apps.posts.models import Post

from .post_serializers import embed_or_unavailable


def embed_post(post: Post | None, context: dict[str, Any]) -> dict[str, Any]:
    """A post card for places outside the feed (chat messages). The reader's
    own access is checked: deleted or hidden posts come back unavailable."""
    return embed_or_unavailable(post, context, check_access=True)
