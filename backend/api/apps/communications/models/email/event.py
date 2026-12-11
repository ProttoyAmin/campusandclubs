from django.db import models

from .enums import EmailEventType, EmailProvider


class EmailEvent(models.Model):
    """One tracking webhook (sent, delivered, opened, clicked, bounced...).

    Kept even when no recipient matches, so nothing the provider tells us is
    lost. `_raw` is the provider's whole payload."""
    email = models.ForeignKey("communications.Email", on_delete=models.SET_NULL, null=True, blank=True,
                              related_name="events")
    recipient = models.ForeignKey("communications.EmailRecipient", on_delete=models.SET_NULL, null=True,
                                  blank=True, related_name="events")

    provider = models.CharField(max_length=32, choices=EmailProvider.choices, default=EmailProvider.RESEND)
    #: the provider's id for this event (Resend: the svix-id header); unique,
    #: so a webhook the provider retries is stored once
    event_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    event_type = models.CharField(max_length=32, choices=EmailEventType.choices, default=EmailEventType.UNKNOWN)
    #: the provider's own name for it, e.g. "email.delivery_delayed"
    esp_event_type = models.CharField(max_length=64, blank=True, default="")
    provider_message_id = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    address = models.CharField(max_length=254, blank=True, default="")
    occurred_at = models.DateTimeField(null=True, blank=True)

    reject_reason = models.CharField(max_length=32, blank=True, default="")
    description = models.TextField(blank=True, default="")
    mta_response = models.TextField(blank=True, default="")
    click_url = models.TextField(blank=True, default="")
    user_agent = models.TextField(blank=True, default="")
    tags = models.JSONField(default=list, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    _raw = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.event_type} {self.address} ({self.provider_message_id})"
