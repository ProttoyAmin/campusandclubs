"""Deletes every bot and everything they made."""
from django.contrib.contenttypes.models import ContentType
from django.db import transaction

from apps.clubs.models import Club
from apps.interactions.models import Comment, Like
from apps.posts.models import Post

from ..marks import bots


def wipe() -> dict:
    ids = list(bots().values_list("pk", flat=True))
    if not ids:
        return {"users": 0}
    with transaction.atomic():
        post_ct = ContentType.objects.get_for_model(Post)
        bot_posts = Post.objects.filter(author_id__in=ids).values_list("pk", flat=True)
        # Likes and comments point at posts through a generic key (no cascade).
        Like.objects.filter(content_type=post_ct, object_id__in=bot_posts).delete()
        Comment.objects.filter(content_type=post_ct, object_id__in=bot_posts).delete()
        posts, _ = Post.objects.filter(author_id__in=ids).delete()  # author is SET_NULL, so delete first
        clubs, _ = Club.objects.filter(owner_id__in=ids).delete()
        users, _ = bots().delete()
    return {"posts": posts, "clubs": clubs, "rows": users}
