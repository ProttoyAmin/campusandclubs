"""
- Every new post gets its PostStats row (bulk_create skips this;
  counters.bump creates missing rows on demand).
- like_count follows interactions.Like rows on posts, whichever endpoint
  made them.
"""
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from apps.interactions.models import Like
from apps.posts.models import Post, PostStats


@receiver(post_save, sender=Post, dispatch_uid="posts.create_stats")
def create_stats(sender, instance: Post, created: bool, raw: bool = False, **kwargs) -> None:
    if created and not raw:
        PostStats.objects.get_or_create(post=instance)


def _post_ct_id():
    from django.contrib.contenttypes.models import ContentType
    return ContentType.objects.get_for_model(Post).pk


@receiver(post_save, sender=Like, dispatch_uid="posts.like_created")
def like_created(sender, instance: Like, created: bool, raw: bool = False, **kwargs) -> None:
    if created and not raw and instance.content_type_id == _post_ct_id():
        from apps.posts.services.counters import bump
        bump(instance.object_id, "like_count")


@receiver(post_delete, sender=Like, dispatch_uid="posts.like_deleted")
def like_deleted(sender, instance: Like, **kwargs) -> None:
    if instance.content_type_id == _post_ct_id():
        from apps.posts.services.counters import bump
        bump(instance.object_id, "like_count", -1)
