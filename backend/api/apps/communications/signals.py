"""Anymail webhook receivers.

Anymail's views (communications/anymail/resend/tracking/ and
.../resend/inbound/) check the webhook signature, parse the payload and
send the `tracking` / `inbound` signals. These receivers turn the event into
a typed dataclass and hand it to EmailEventService.

An exception here makes Anymail answer 400/500, and Resend then retries the
webhook later, which is what we want for a database hiccup. Events are
stored once, so retries are harmless.
"""
import logging

from anymail.signals import AnymailInboundEvent, AnymailTrackingEvent, inbound, tracking
from django.dispatch import receiver

from apps.communications.services.email.event_service import EmailEventService
from apps.communications.webhooks.events import InboundMessage, TrackingEvent

logger = logging.getLogger(__name__)


@receiver(tracking, dispatch_uid="communications.on_tracking_event")
def on_tracking_event(sender, event: AnymailTrackingEvent, esp_name: str, **kwargs) -> None:
    typed = TrackingEvent.from_anymail(event, esp_name)
    EmailEventService().record_tracking(typed)


@receiver(inbound, dispatch_uid="communications.on_inbound_email")
def on_inbound_email(sender, event: AnymailInboundEvent, esp_name: str, **kwargs) -> None:
    typed = InboundMessage.from_anymail(event, esp_name)
    EmailEventService().record_inbound(typed)
