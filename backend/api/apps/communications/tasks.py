"""Celery tasks for email. Used when settings.EMAIL_SEND_ASYNC is True;
otherwise EmailService sends inline once the request's transaction commits.

    send_email_task(email_id)                 split into chunks, queue each
    send_email_chunk_task(email_id, ids)      send one chunk (<= 100 for Resend)

Chunks are retried on their own, and only for the recipients whose failure
is worth retrying (network / 5xx / 429). Resend allows about 2 requests a
second by default, hence the rate limit.
"""
import logging

from celery import shared_task

logger = logging.getLogger(__name__)

MAX_CHUNK_RETRIES = 3


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def send_email_task(self, email_id: str) -> str:
    from apps.communications.services.email.email_service import EmailService
    return str(EmailService().process(email_id).status)


@shared_task(bind=True, rate_limit="2/s", max_retries=MAX_CHUNK_RETRIES, acks_late=True)
def send_email_chunk_task(self, email_id: str, recipient_ids: list[int]) -> dict:
    from apps.communications.services.email.email_service import EmailService
    try:
        result = EmailService().process_chunk(email_id, recipient_ids)
    except Exception as error:  # a DB/network error before anything was recorded
        logger.exception("Email %s chunk crashed", email_id)
        raise self.retry(exc=error, countdown=_backoff(self.request.retries))

    if result.retryable_ids and self.request.retries < MAX_CHUNK_RETRIES:
        raise self.retry(args=(email_id, result.retryable_ids), countdown=_backoff(self.request.retries))
    return {"sent": result.sent, "failed": result.failed}


def _backoff(retries: int) -> int:
    return min(60 * 2 ** retries, 15 * 60)
