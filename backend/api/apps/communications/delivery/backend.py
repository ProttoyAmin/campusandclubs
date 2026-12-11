"""Strategies that hand messages to a plain Django email backend."""
from __future__ import annotations

import logging
import uuid
from typing import ClassVar, Sequence

from django.conf import settings
from django.core.mail import EmailMultiAlternatives, get_connection

from .base import DeliveryResult, DeliveryStatus, EmailDeliveryStrategy, OutboundEmail

logger = logging.getLogger(__name__)


def build_django_message(message: OutboundEmail, cls: type[EmailMultiAlternatives] = EmailMultiAlternatives,
                         to: list[str] | None = None) -> EmailMultiAlternatives:
    email = cls(
        subject=message.subject,
        body=message.text or message.html,
        from_email=message.from_email or settings.DEFAULT_FROM_EMAIL,
        to=to if to is not None else [message.to],
        reply_to=list(message.reply_to) or None,
        headers=dict(message.headers) or None,
    )
    if message.text:
        email.attach_alternative(message.html, "text/html")
    else:
        email.content_subtype = "html"
    return email


class DjangoBackendStrategy(EmailDeliveryStrategy):
    """Sends through `backend_path` (any Django EMAIL_BACKEND). The backend
    gives no message ids, so a local one is made up."""
    name: ClassVar[str] = "other"
    backend_path: ClassVar[str] = "django.core.mail.backends.smtp.EmailBackend"
    batch_size: ClassVar[int] = 50

    def send_batch(self, messages: Sequence[OutboundEmail]) -> list[DeliveryResult]:
        results: list[DeliveryResult] = []
        try:
            connection = get_connection(self.backend_path, fail_silently=False)
            connection.open()
        except Exception as error:  # noqa: BLE001 - reported as failed results
            logger.exception("%s: could not open a connection", self.name)
            return self.failed(messages, error)
        try:
            for message in messages:
                try:
                    sent = connection.send_messages([build_django_message(message)])
                except Exception as error:  # noqa: BLE001
                    logger.exception("%s: sending to %s failed", self.name, message.to)
                    results.append(DeliveryResult(ref=message.ref, status=DeliveryStatus.FAILED,
                                                  error=str(error)[:2000]))
                    continue
                message_id = f"{self.name}-{uuid.uuid4()}"
                results.append(DeliveryResult(
                    ref=message.ref,
                    status=DeliveryStatus.SENT if sent else DeliveryStatus.FAILED,
                    provider_message_id=message_id,
                    error="" if sent else "The backend reported nothing sent.",
                    raw={"backend": self.backend_path, "message_id": message_id, "sent": sent},
                ))
        finally:
            connection.close()
        return results


class ConsoleStrategy(DjangoBackendStrategy):
    """Dev: prints every email to the runserver console."""
    name: ClassVar[str] = "console"
    backend_path: ClassVar[str] = "django.core.mail.backends.console.EmailBackend"


class SmtpStrategy(DjangoBackendStrategy):
    """Plain SMTP using the EMAIL_HOST* settings."""
    name: ClassVar[str] = "smtp"
    backend_path: ClassVar[str] = "django.core.mail.backends.smtp.EmailBackend"
