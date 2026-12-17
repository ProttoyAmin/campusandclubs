"""
Threads, part 2: move existing data onto the thread model.

1. Empty content becomes "" (the column turns NOT NULL in part 3).
2. `original_post` becomes a repost (no content, no media) or a quote.
3. Comments on posts become reply posts (same author, text, time; nested
   comments keep their nesting through `reply_to`), and likes on those
   comments are copied onto the new reply posts. The old comment rows are
   left in place; they are removed in a later cleanup.
4. Shares of posts are copied into PostShare (channel "external").
5. PostStats is filled for every post.

Not reversible: going back needs a database restore.
"""

from django.db import migrations
from django.db.models import Count


def forwards(apps, schema_editor):
    Post = apps.get_model("posts", "Post")
    PostStats = apps.get_model("posts", "PostStats")
    PostShare = apps.get_model("posts", "PostShare")
    ContentType = apps.get_model("contenttypes", "ContentType")
    Comment = apps.get_model("interactions", "Comment")
    Like = apps.get_model("interactions", "Like")
    Share = apps.get_model("interactions", "Share")
    Media = apps.get_model("media", "Media")

    post_ct, _ = ContentType.objects.get_or_create(app_label="posts", model="post")
    comment_ct, _ = ContentType.objects.get_or_create(app_label="interactions", model="comment")

    # 1. content
    Post.objects.filter(content__isnull=True).update(content="")

    # 2. original_post -> repost / quote
    with_media = set(
        Media.objects.filter(content_type=post_ct).values_list("object_id", flat=True))
    seen_reposts = set()
    for post in Post.objects.filter(original_post__isnull=False).order_by("created_at"):
        bare = not (post.content or "").strip() and str(post.pk) not in with_media
        if bare:
            post.kind, post.repost_of_id = "repost", post.original_post_id
            key = (post.author_id, post.original_post_id)
            if key in seen_reposts and not post.is_deleted:
                post.is_deleted = True  # one live repost per author per post
                post.deleted_at = post.created_at
            seen_reposts.add(key)
        else:
            post.kind, post.quote_of_id = "quote", post.original_post_id
        post.save(update_fields=["kind", "repost_of", "quote_of", "is_deleted", "deleted_at"])

    # 3. comments -> reply posts (parents are older than their children)
    posts = {str(p.pk): p for p in Post.objects.all()}
    new_post_for = {}  # comment id -> reply Post
    for comment in Comment.objects.filter(content_type=post_ct).order_by("created_at", "id"):
        if comment.parent_id and comment.parent_id in new_post_for:
            parent = new_post_for[comment.parent_id]
            root_id = parent.root_id
            depth = parent.depth + 1
        else:
            parent = posts.get(str(comment.object_id))
            if parent is None:
                continue  # the post is gone
            root_id = parent.pk
            depth = 1
        root = posts.get(str(root_id))
        reply = Post.objects.create(
            author_id=comment.author_id,
            kind="reply",
            reply_to_id=parent.pk,
            root_id=root_id,
            depth=depth,
            club_id=root.club_id if root else None,
            content=comment.content or "",
            is_edited=comment.is_edited,
            created_at=comment.created_at,
            reply_policy="members" if root and root.club_id else "everyone",
        )
        new_post_for[comment.id] = reply

    if new_post_for:
        comment_likes = Like.objects.filter(
            content_type=comment_ct, object_id__in=list(new_post_for.keys()))
        Like.objects.bulk_create(
            [Like(user_id=lk.user_id, content_type=post_ct, object_id=new_post_for[lk.object_id].pk)
             for lk in comment_likes],
            ignore_conflicts=True,
        )

    # 4. shares
    PostShare.objects.bulk_create([
        PostShare(post_id=s.object_id, user_id=s.user_id, channel="external")
        for s in Share.objects.filter(content_type=post_ct)
        if str(s.object_id) in posts
    ])

    # 5. stats
    def counts(qs, field):
        return {str(r[field]): r["n"] for r in qs.values(field).annotate(n=Count("pk"))}

    live = Post.objects.filter(is_deleted=False)
    replies = counts(live.filter(kind="reply"), "reply_to")
    quotes = counts(live.filter(kind="quote"), "quote_of")
    reposts = counts(live.filter(kind="repost"), "repost_of")
    likes = counts(Like.objects.filter(content_type=post_ct), "object_id")
    shares = counts(PostShare.objects.all(), "post")
    PostStats.objects.bulk_create([
        PostStats(
            post_id=pk,
            reply_count=replies.get(pk, 0), quote_count=quotes.get(pk, 0),
            repost_count=reposts.get(pk, 0), like_count=likes.get(pk, 0),
            share_count=shares.get(pk, 0),
        )
        for pk in (str(p) for p in Post.objects.values_list("pk", flat=True))
    ], batch_size=1000, ignore_conflicts=True)


class Migration(migrations.Migration):

    dependencies = [
        ("posts", "0003_threads_schema"),
        ("interactions", "__latest__"),
        ("media", "__latest__"),
        ("contenttypes", "__latest__"),
    ]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
