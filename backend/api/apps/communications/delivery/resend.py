"""Resend through Anymail.

Messages with identical content (a club broadcast) go out as one Resend batch
call of up to 100: each address still gets its own message and its own
Resend id. Anything personalised goes out one by one.

Every message carries {"email_id", "recipient_id"} metadata. Anymail puts it
in an X-Metadata header and hands it back on tracking webhooks, which is how
an event finds its row even without the Resend id.
"""
from __future__ import annotations

import logging
from itertools import groupby
from typing import Any, ClassVar, Sequence

from anymail.exceptions import AnymailError
from anymail.message import AnymailMessage
from django.core.mail import get_connection

from .backend import build_django_message
from .base import DeliveryResult, DeliveryStatus, EmailDeliveryStrategy, OutboundEmail

logger = logging.getLogger(__name__)

_STATUS = {
    "sent": DeliveryStatus.SENT,
    "queued": DeliveryStatus.QUEUED,
    "scheduled": DeliveryStatus.QUEUED,
}


class ResendStrategy(EmailDeliveryStrategy):
    name: ClassVar[str] = "resend"
    backend_path: ClassVar[str] = "anymail.backends.resend.EmailBackend"
    batch_size: ClassVar[int] = 100  # Resend's batch limit
    supports_tracking: ClassVar[bool] = True

    def send_batch(self, messages: Sequence[OutboundEmail]) -> list[DeliveryResult]:
        if not messages:
            return []
        try:
            connection = get_connection(self.backend_path, fail_silently=False)
        except Exception as error:  # noqa: BLE001
            logger.exception("resend: could not build a connection")
            return self.failed(messages, error)

        by_ref: dict[str, DeliveryResult] = {}
        ordered = sorted(messages, key=lambda m: repr(m.content_key()))
        for _, group in groupby(ordered, key=lambda m: repr(m.content_key())):
            group = list(group)
            sent = self._send_shared(group, connection) if len(group) > 1 else [self._send_one(group[0], connection)]
            by_ref.update({r.ref: r for r in sent})
        return [by_ref[m.ref] for m in messages]

    # ---- one message --------------------------------------------------

    def _send_one(self, message: OutboundEmail, connection) -> DeliveryResult:
        email = build_django_message(message, cls=AnymailMessage)
        assert isinstance(email, AnymailMessage)
        email.metadata = dict(message.metadata)
        if message.tags:
            email.tags = list(message.tags)
        email.connection = connection
        try:
            email.send()
        except AnymailError as error:
            logger.warning("resend: send to %s failed: %s", message.to, error)
            return DeliveryResult(ref=message.ref, status=DeliveryStatus.FAILED, error=str(error)[:2000],
                                  raw=_error_raw(error))
        except Exception as error:  # noqa: BLE001
            logger.exception("resend: send to %s failed", message.to)
            return DeliveryResult(ref=message.ref, status=DeliveryStatus.FAILED, error=str(error)[:2000])
        return self._result(message, email)

    # ---- a shared-content batch ----------------------------------------

    def _send_shared(self, group: list[OutboundEmail], connection) -> list[DeliveryResult]:
        first = group[0]
        shared_metadata = {k: v for k, v in first.metadata.items() if k != "recipient_id"}
        email = build_django_message(first, cls=AnymailMessage, to=[m.to for m in group])
        assert isinstance(email, AnymailMessage)
        email.metadata = shared_metadata
        if first.tags:
            email.tags = list(first.tags)
        # An empty merge_data turns on Resend's batch endpoint: one message
        # per "to" address, nobody sees the other addresses.
        email.merge_data = {}
        email.merge_metadata = {m.to: {"recipient_id": m.metadata.get("recipient_id", m.ref)} for m in group}
        email.connection = connection
        try:
            email.send()
        except AnymailError as error:
            logger.warning("resend: batch of %d failed: %s", len(group), error)
            return self.failed(group, error, _error_raw(error))
        except Exception as error:  # noqa: BLE001
            logger.exception("resend: batch of %d failed", len(group))
            return self.failed(group, error)
        return [self._result(m, email) for m in group]

    # ---- helpers ------------------------------------------------------

    def _result(self, message: OutboundEmail, email: AnymailMessage) -> DeliveryResult:
        status = email.anymail_status
        recipient = status.recipients.get(message.to.lower()) or status.recipients.get(message.to)
        rstatus = getattr(recipient, "status", None)
        message_id = getattr(recipient, "message_id", None) or (
            status.message_id if isinstance(status.message_id, str) else None)
        raw: dict[str, Any] = {
            "message_id": message_id,
            "status": rstatus,
            "esp_response": _response_json(status.esp_response),
        }
        if rstatus in _STATUS:
            return DeliveryResult(ref=message.ref, status=_STATUS[rstatus], provider_message_id=message_id, raw=raw)
        return DeliveryResult(ref=message.ref, status=DeliveryStatus.FAILED, provider_message_id=message_id,
                              error=f"Resend reported status {rstatus!r}.", raw=raw)


def _response_json(response) -> Any:
    if response is None:
        return None
    try:
        return response.json()
    except Exception:  # noqa: BLE001
        return getattr(response, "text", None)


def _error_raw(error: AnymailError) -> dict[str, Any]:
    return {"error": str(error), "status_code": getattr(error, "status_code", None),
            "esp_response": _response_json(getattr(error, "response", None))}
