"""
Model events -> notifier calls. Nothing else lives here.

Follows are NOT handled here: ConnectionService calls the notifier directly
(apps/connections/services/notices.py). Club notices go through
apps.clubs.services.notifier. Likes and comments have no service of their
own yet, so they stay on signals.
"""
from __future__ import annotations

from typing import Any

from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from apps.interactions.models import Comment, Like
from apps.notifications.models.enums import NotificationVerb
from apps.notifications.services.notifier import notifier


def _post_of(obj: Any):
    """The Post an interaction is on, or None (likes on comments etc.)."""
    from apps.posts.models import Post

    target = getattr(obj, "content_object", None)
    return target if isinstance(target, Post) else None


# ---- likes -------------------------------------------------------------

@receiver(post_save, sender=Like, dispatch_uid="notifications.like_created")
def like_created(sender, instance: Like, created: bool, **kwargs: Any) -> None:
    post = _post_of(instance) if created else None
    # Post.author is SET_NULL: a post whose author is gone notifies nobody.
    if post is not None and post.author_id is not None:
        notifier.notify(recipient=post.author, verb=NotificationVerb.LIKE, actor=instance.user, target=post)


@receiver(post_delete, sender=Like, dispatch_uid="notifications.like_deleted")
def like_deleted(sender, instance: Like, **kwargs: Any) -> None:
    post = _post_of(instance)
    if post is not None and post.author_id is not None:
        notifier.withdraw(recipient=post.author, verb=NotificationVerb.LIKE, actor=instance.user, target=post)


# ---- comments and replies ----------------------------------------------

def _comment_notice(comment: Comment):
    """(recipient, verb, target) for a comment, or None."""
    if comment.parent_id is not None:
        parent = comment.parent
        return (parent.author, NotificationVerb.REPLY, parent) if parent and parent.author_id else None
    post = _post_of(comment)
    if post is None or post.author_id is None:
        return None
    return post.author, NotificationVerb.COMMENT, post


@receiver(post_save, sender=Comment, dispatch_uid="notifications.comment_created")
def comment_created(sender, instance: Comment, created: bool, **kwargs: Any) -> None:
    notice = _comment_notice(instance) if created else None
    if notice:
        recipient, verb, target = notice
        notifier.notify(recipient=recipient, verb=verb, actor=instance.author, target=target)


@receiver(post_delete, sender=Comment, dispatch_uid="notifications.comment_deleted")
def comment_deleted(sender, instance: Comment, **kwargs: Any) -> None:
    try:
        notice = _comment_notice(instance)
    except Comment.DoesNotExist:  # parent deleted in the same cascade
        notice = None
    if notice:
        recipient, verb, target = notice
        notifier.withdraw(recipient=recipient, verb=verb, actor=instance.author, target=target)
