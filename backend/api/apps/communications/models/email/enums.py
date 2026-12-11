from django.db import models


class EmailType(models.TextChoices):
    SYSTEM = "system", "SYSTEM"
    CLUB = "club", "CLUB"
    OTHER = "other", "Other"


class EmailStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    QUEUED = "queued", "Queued"
    SENDING = "sending", "Sending"
    SENT = "sent", "Sent"
    PARTIALLY_FAILED = "partially_failed", "Partially Failed"
    FAILED = "failed", "Failed"


class EmailRecipientType(models.TextChoices):
    TO = "to", "To"
    CC = "cc", "Cc"
    BCC = "bcc", "Bcc"


class EmailRecipientStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    SENDING = "sending", "Sending"
    SENT = "sent", "Sent"
    DEFERRED = "deferred", "Deferred"
    DELIVERED = "delivered", "Delivered"
    OPENED = "opened", "Opened"
    CLICKED = "clicked", "Clicked"
    BOUNCED = "bounced", "Bounced"
    COMPLAINED = "complained", "Marked as spam"
    FAILED = "failed", "Failed"


#: How far along a recipient is. A webhook only moves a recipient forward,
#: so a late "delivered" never overwrites "opened". Bounces, complaints and
#: failures are final and win over everything.
RECIPIENT_STATUS_RANK: dict[str, int] = {
    EmailRecipientStatus.PENDING: 0,
    EmailRecipientStatus.SENDING: 1,
    EmailRecipientStatus.SENT: 2,
    EmailRecipientStatus.DEFERRED: 3,
    EmailRecipientStatus.DELIVERED: 4,
    EmailRecipientStatus.OPENED: 5,
    EmailRecipientStatus.CLICKED: 6,
    EmailRecipientStatus.FAILED: 7,
    EmailRecipientStatus.BOUNCED: 8,
    EmailRecipientStatus.COMPLAINED: 9,
}


class EmailProvider(models.TextChoices):
    RESEND = "resend", "Resend"
    SMTP = "smtp", "SMTP"
    CONSOLE = "console", "Console"
    OTHER = "other", "Other"


class EmailEventType(models.TextChoices):
    """Anymail's normalized event types (anymail.signals.EventType)."""
    QUEUED = "queued", "Queued"
    SENT = "sent", "Sent"
    REJECTED = "rejected", "Rejected"
    FAILED = "failed", "Failed"
    BOUNCED = "bounced", "Bounced"
    DEFERRED = "deferred", "Deferred"
    DELIVERED = "delivered", "Delivered"
    AUTORESPONDED = "autoresponded", "Autoresponded"
    OPENED = "opened", "Opened"
    CLICKED = "clicked", "Clicked"
    COMPLAINED = "complained", "Complained"
    UNSUBSCRIBED = "unsubscribed", "Unsubscribed"
    SUBSCRIBED = "subscribed", "Subscribed"
    INBOUND = "inbound", "Inbound"
    INBOUND_FAILED = "inbound_failed", "Inbound failed"
    UNKNOWN = "unknown", "Unknown"
