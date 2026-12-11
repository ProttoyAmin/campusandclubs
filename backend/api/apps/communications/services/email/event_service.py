"""What happens when a provider tells us about an email.

Tracking (sent / delivered / opened / clicked / bounced...): every event is
stored as an EmailEvent, once (keyed on the provider's event id), and the
matching recipient moves forward. Matching uses the provider's message id,
then the recipient_id we put in the message's metadata.

Inbound: an email someone sent us is stored as an InboundEmail.
"""
from __future__ import annotations

import logging
from typing import Optional

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.communications.models import (
    RECIPIENT_STATUS_RANK,
    EmailEvent,
    EmailEventType,
    EmailRecipient,
    EmailRecipientStatus,
    InboundEmail,
)
from apps.communications.repositories import (
    EmailEventRepository,
    EmailRecipientRepository,
    InboundEmailRepository,
)
from apps.communications.webhooks.events import InboundMessage, TrackingEvent

logger = logging.getLogger(__name__)

#: tracking event -> the recipient status it means, and the timestamp field it sets
EVENT_EFFECT: dict[EmailEventType, tuple[EmailRecipientStatus, Optional[str]]] = {
    EmailEventType.QUEUED: (EmailRecipientStatus.SENT, None),
    EmailEventType.SENT: (EmailRecipientStatus.SENT, "sent_at"),
    EmailEventType.DEFERRED: (EmailRecipientStatus.DEFERRED, None),
    EmailEventType.DELIVERED: (EmailRecipientStatus.DELIVERED, "delivered_at"),
    EmailEventType.OPENED: (EmailRecipientStatus.OPENED, "opened_at"),
    EmailEventType.CLICKED: (EmailRecipientStatus.CLICKED, "clicked_at"),
    EmailEventType.BOUNCED: (EmailRecipientStatus.BOUNCED, "bounced_at"),
    EmailEventType.REJECTED: (EmailRecipientStatus.BOUNCED, "bounced_at"),
    EmailEventType.COMPLAINED: (EmailRecipientStatus.COMPLAINED, "complained_at"),
    EmailEventType.FAILED: (EmailRecipientStatus.FAILED, "failed_at"),
}


class EmailEventService:
    def __init__(self) -> None:
        self.events = EmailEventRepository()
        self.recipients = EmailRecipientRepository()
        self.inbound = InboundEmailRepository()

    # ---- tracking -----------------------------------------------------

    def record_tracking(self, event: TrackingEvent) -> Optional[EmailEvent]:
        """Store the event and move its recipient forward. Returns None for
        an event already stored (the provider retried the webhook)."""
        if event.event_id and self.events.exists(event_id=event.event_id):
            return None

        recipient = self._match(event)
        try:
            with transaction.atomic():
                stored = self.events.create(
                    email=recipient.email if recipient else None,
                    recipient=recipient,
                    provider=event.provider,
                    event_id=event.event_id,
                    event_type=event.event_type,
                    esp_event_type=event.esp_event_type,
                    provider_message_id=event.message_id,
                    address=event.recipient,
                    occurred_at=event.timestamp,
                    reject_reason=event.reject_reason,
                    description=event.description,
                    mta_response=event.mta_response,
                    click_url=event.click_url,
                    user_agent=event.user_agent,
                    tags=list(event.tags),
                    metadata=event.metadata,
                    _raw=event.raw,
                )
                if recipient is not None:
                    self._apply(recipient, event)
        except IntegrityError:
            # The same event, stored by a parallel request a moment ago.
            if event.event_id and self.events.exists(event_id=event.event_id):
                return None
            raise
        if recipient is None:
            logger.info("Email event %s (%s) matched no recipient", event.event_id, event.message_id)
        return stored

    def _match(self, event: TrackingEvent) -> Optional[EmailRecipient]:
        if event.message_id:
            recipient = self.recipients.by_provider_message_id(event.message_id)
            if recipient is not None:
                return recipient
        if event.recipient_id and event.recipient_id.isdigit():
            recipient = (self.recipients.get_queryset().select_related("email")
                         .filter(id=int(event.recipient_id)).first())
            if recipient is not None and (not event.email_id or str(recipient.email_id) == event.email_id):
                return recipient
        return None

    def _apply(self, recipient: EmailRecipient, event: TrackingEvent) -> None:
        effect = EVENT_EFFECT.get(event.event_type)
        if effect is None:
            return
        status, stamp_field = effect
        at = event.timestamp or timezone.now()
        fields: list[str] = []
        if stamp_field and getattr(recipient, stamp_field) is None:
            setattr(recipient, stamp_field, at)
            fields.append(stamp_field)
        if RECIPIENT_STATUS_RANK[status] > RECIPIENT_STATUS_RANK.get(recipient.status, 0):
            recipient.status = status
            fields.append("status")
        if event.event_type in (EmailEventType.BOUNCED, EmailEventType.REJECTED, EmailEventType.FAILED):
            recipient.last_error = event.description or event.reject_reason
            fields.append("last_error")
        if not recipient.provider_message_id and event.message_id:
            recipient.provider_message_id = event.message_id
            fields.append("provider_message_id")
        if fields:
            recipient.save(update_fields=[*fields, "updated_at"])

    # ---- inbound ------------------------------------------------------

    def record_inbound(self, message: InboundMessage) -> Optional[InboundEmail]:
        if message.event_id and self.inbound.exists(event_id=message.event_id):
            return None
        try:
            return self.inbound.create(
                provider=message.provider,
                event_id=message.event_id,
                provider_email_id=message.provider_email_id,
                from_address=message.from_address,
                from_name=message.from_name,
                to=list(message.to),
                cc=list(message.cc),
                reply_to=list(message.reply_to),
                subject=message.subject[:998],
                text=message.text,
                html=message.html,
                headers=[list(h) for h in message.headers],
                message_id_header=message.message_id_header[:998],
                in_reply_to=message.in_reply_to[:998],
                attachments=[{"filename": a.filename, "content_type": a.content_type, "size": a.size,
                              "content_id": a.content_id, "inline": a.inline} for a in message.attachments],
                spam_detected=message.spam_detected,
                spam_score=message.spam_score,
                received_at=message.timestamp,
                _raw=message.raw,
            )
        except IntegrityError:
            if message.event_id and self.inbound.exists(event_id=message.event_id):
                return None
            raise
