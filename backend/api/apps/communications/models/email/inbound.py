from django.db import models

from .enums import EmailProvider


class InboundEmail(models.Model):
    """An email someone sent to one of our addresses (Resend inbound).
    Attachments are listed (name, type, size), not stored. `_raw` is the
    webhook payload Resend posted."""
    provider = models.CharField(max_length=32, choices=EmailProvider.choices, default=EmailProvider.RESEND)
    event_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    provider_email_id = models.CharField(max_length=255, null=True, blank=True, db_index=True)

    from_address = models.CharField(max_length=254, blank=True, default="")
    from_name = models.CharField(max_length=255, blank=True, default="")
    to = models.JSONField(default=list, blank=True)
    cc = models.JSONField(default=list, blank=True)
    reply_to = models.JSONField(default=list, blank=True)
    subject = models.CharField(max_length=998, blank=True, default="")
    text = models.TextField(blank=True, default="")
    html = models.TextField(blank=True, default="")
    headers = models.JSONField(default=list, blank=True)
    message_id_header = models.CharField(max_length=998, blank=True, default="")
    in_reply_to = models.CharField(max_length=998, blank=True, default="")
    attachments = models.JSONField(default=list, blank=True)
    spam_detected = models.BooleanField(null=True, blank=True)
    spam_score = models.FloatField(null=True, blank=True)

    received_at = models.DateTimeField(null=True, blank=True)
    _raw = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.from_address}: {self.subject}"
