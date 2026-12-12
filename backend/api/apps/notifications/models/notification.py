from typing import TYPE_CHECKING

from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.utils import timezone

from core.ids import UUIDv7PrimaryKey

from .enums import NotificationVerb

if TYPE_CHECKING:
    from django.db.models.fields.related_descriptors import RelatedManager

    from apps.notifications.models import NotificationActor


class Notification(models.Model):
    """
    One notice for one recipient. Several actors can share it
    ("Ana and 3 others liked your post"); see services/notifier.py.

    State changes go through NotificationService (services/notification_service.py),
    which also pushes them over the realtime socket. Don't flip the flags here.
    """

    id = UUIDv7PrimaryKey()
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
    )

    # Polymorphic target. Text, because targets can be clubs (integer key)
    # or posts/users (UUID key).
    target_ct = models.ForeignKey(ContentType, on_delete=models.CASCADE, null=True, blank=True)
    target_id = models.CharField(max_length=64, null=True, blank=True)
    target = GenericForeignKey('target_ct', 'target_id')

    verb = models.CharField(max_length=50, choices=NotificationVerb)
    # Set by callers that write their own sentence (club notices). Others get
    # their text from the verb registry (services/verbs.py).
    description = models.TextField(blank=True, null=True)

    is_read = models.BooleanField(default=False)
    is_seen = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    seen_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    # Last time an actor joined (aggregation). Lists sort by this, so an
    # aggregated notice moves back to the top.
    updated_at = models.DateTimeField(default=timezone.now, db_index=True)

    if TYPE_CHECKING:
        actors: "RelatedManager[NotificationActor]"

    class Meta:
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['recipient', 'is_read']),
            models.Index(fields=['recipient', 'is_seen']),
            models.Index(fields=['recipient', 'verb']),
            models.Index(fields=['recipient', '-updated_at']),
            models.Index(fields=['recipient', 'verb', 'target_ct', 'target_id']),
        ]
        verbose_name = 'Notification'
        verbose_name_plural = 'Notifications'

    def __str__(self):
        return f"Notification {self.verb} for user {self.recipient_id}"
