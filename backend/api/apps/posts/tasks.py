from celery import shared_task


@shared_task(name="posts.flush_views")
def flush_views() -> int:
    """Move counted views from Redis into PostViewDaily and PostStats."""
    from apps.posts.services.view_service import ViewRecorder
    recorder = ViewRecorder()
    total = 0
    while (n := recorder.flush()):
        total += n
    return total


@shared_task(name="posts.prune_view_rows")
def prune_view_rows(days: int = 90) -> int:
    """Raw per-viewer rows are kept 90 days (daily rollups keep the history)."""
    from datetime import timedelta

    from django.utils import timezone

    from apps.posts.models import PostViewDaily
    deleted, _ = PostViewDaily.objects.filter(day__lt=timezone.localdate() - timedelta(days=days)).delete()
    return deleted
