from django.conf import settings
from django.db import models
from .enums import EmailRecipientType, EmailRecipientStatus


class EmailRecipient(models.Model):
    email = models.ForeignKey("communications.Email", on_delete=models.CASCADE, related_name='recipients')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="email_recipients",
    )
    #: the address the email went to (the user can change theirs later)
    address = models.EmailField(max_length=254, blank=True, default="")

    recipient_type = models.CharField(
        max_length=8,
        choices=EmailRecipientType.choices,
        default=EmailRecipientType.TO,
    )

    status = models.CharField(
        max_length=32,
        choices=EmailRecipientStatus.choices,
        default=EmailRecipientStatus.PENDING,
    )

    #: the provider's id for this one message; tracking webhooks carry it
    provider_message_id = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    last_error = models.TextField(blank=True, default="")
    #: what the provider returned for this message
    _raw = models.JSONField(default=dict, blank=True)

    sent_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    opened_at = models.DateTimeField(null=True, blank=True)
    clicked_at = models.DateTimeField(null=True, blank=True)
    bounced_at = models.DateTimeField(null=True, blank=True)
    complained_at = models.DateTimeField(null=True, blank=True)
    failed_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True)

    class Meta:
        indexes = [models.Index(fields=["email", "status"])]

    def __str__(self):
        return f"{self.email} - {self.address or self.user}"
