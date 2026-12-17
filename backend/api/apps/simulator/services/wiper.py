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
        # Real people's posts that bots replied to, quoted or reposted: recount after.
        touched = set()
        for row in Post.objects.filter(author_id__in=ids).values_list("reply_to_id", "quote_of_id", "repost_of_id"):
            touched.update(pk for pk in row if pk)
        touched.update(Like.objects.filter(user_id__in=ids, content_type=post_ct).values_list("object_id", flat=True))
        posts, _ = Post.objects.filter(author_id__in=ids).delete()  # author is SET_NULL, so delete first
        clubs, _ = Club.objects.filter(owner_id__in=ids).delete()
        users, _ = bots().delete()
        from apps.posts.services.counters import recount
        recount(list(Post.objects.filter(pk__in=touched).values_list("pk", flat=True)))
    return {"posts": posts, "clubs": clubs, "rows": users}
