"""The contract every email delivery strategy follows.

A strategy is the "how it leaves the building" part of sending an email:
console in dev, Resend in prod, SMTP or anything else later. The service
builds `OutboundEmail`s and gets one `DeliveryResult` back per message, so it
never needs to know which provider is behind it.

Pick one with settings.EMAIL_DELIVERY_STRATEGY (see `get_email_strategy`).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, ClassVar, Sequence


class DeliveryStatus(StrEnum):
    SENT = "sent"        # the provider accepted it
    QUEUED = "queued"    # accepted, will be sent later by the provider
    FAILED = "failed"    # rejected or the call errored


@dataclass(frozen=True, slots=True)
class OutboundEmail:
    """One message to one address. `ref` is our EmailRecipient id, echoed
    back on the result (and sent to the provider as metadata) so results and
    webhook events can be matched to the right row."""
    ref: str
    to: str
    subject: str
    html: str
    text: str = ""
    from_email: str | None = None
    reply_to: tuple[str, ...] = ()
    headers: dict[str, str] = field(default_factory=dict)
    tags: tuple[str, ...] = ()
    metadata: dict[str, str] = field(default_factory=dict)

    def content_key(self) -> tuple:
        """Messages with the same key can share one batch call."""
        return (self.subject, self.html, self.text, self.from_email, self.reply_to,
                tuple(sorted(self.headers.items())), self.tags,
                tuple(sorted((k, v) for k, v in self.metadata.items() if k != "recipient_id")))


@dataclass(frozen=True, slots=True)
class DeliveryResult:
    ref: str
    status: DeliveryStatus
    provider_message_id: str | None = None
    error: str = ""
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.status is not DeliveryStatus.FAILED


class EmailDeliveryStrategy(ABC):
    #: matches EmailProvider values
    name: ClassVar[str]
    #: the most messages one `send_batch` call should get
    batch_size: ClassVar[int] = 100
    #: does this provider post tracking webhooks?
    supports_tracking: ClassVar[bool] = False

    @abstractmethod
    def send_batch(self, messages: Sequence[OutboundEmail]) -> list[DeliveryResult]:
        """Send every message and return one result per message, in order.
        Must not raise for provider errors: report them as FAILED results."""

    def send(self, message: OutboundEmail) -> DeliveryResult:
        return self.send_batch([message])[0]

    @staticmethod
    def failed(messages: Sequence[OutboundEmail], error: Exception | str,
               raw: dict[str, Any] | None = None) -> list[DeliveryResult]:
        return [DeliveryResult(ref=m.ref, status=DeliveryStatus.FAILED, error=str(error)[:2000],
                               raw=raw or {}) for m in messages]
