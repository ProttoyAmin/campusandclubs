"""Celery tasks for media. Used when settings.MEDIA_PROCESS_ASYNC is True;
otherwise MediaService stores files inside the request."""
from celery import shared_task


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def process_media_task(self, staged_name: str) -> int:
    """Store a staged upload once and mark every row waiting on it READY."""
    from apps.media.services import MediaService
    return len(MediaService().process_staged(staged_name))
