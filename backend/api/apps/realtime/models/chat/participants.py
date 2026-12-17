from django.db import models
from django.conf import settings
from django.utils import timezone
from .chat import Chat


class ChatParticipant(models.Model):
    """One user's membership in one chat, plus everything that is personal to
    that user (pin, mute, archive, unread mark, "deleted chat for me")."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        DECLINED = "declined", "Declined"
        LEFT = "left", "Left"
        REMOVED = "removed", "Removed"
        BLOCKED = "blocked", "Blocked"

    chat = models.ForeignKey(Chat, on_delete=models.CASCADE, related_name="participants")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="chat_participations")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACCEPTED)

    is_admin = models.BooleanField(default=False)
    is_owner = models.BooleanField(default=False)

    # Mute: is_muted=True + muted_until=None means "until I turn it back on".
    is_muted = models.BooleanField(default=False)
    muted_until = models.DateTimeField(null=True, blank=True)
    is_pinned = models.BooleanField(default=False)
    pinned_at = models.DateTimeField(null=True, blank=True)
    is_archived = models.BooleanField(default=False)
    archived_at = models.DateTimeField(null=True, blank=True)
    # Manually marked as unread from the chat list.
    marked_unread = models.BooleanField(default=False)
    # History before this moment is hidden for me ("Clear conversation" and
    # "Delete conversation" both set it).
    cleared_at = models.DateTimeField(null=True, blank=True)
    # "Delete conversation" for me: the chat leaves my inbox until a newer
    # message arrives. Clearing keeps it in the inbox (empty).
    hidden_at = models.DateTimeField(null=True, blank=True)

    # Read watermark: created_at of the newest message this user has seen.
    last_read_at = models.DateTimeField(null=True, blank=True)
    joined_at = models.DateTimeField(auto_now_add=True)
    left_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("chat", "user")
        indexes = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["chat", "status"]),
            models.Index(fields=["user", "is_pinned", "-joined_at"]),
            models.Index(fields=["user", "is_archived"]),
        ]
        verbose_name = "Chat Participant"
        verbose_name_plural = "Chat Participants"

    @property
    def is_currently_muted(self) -> bool:
        if not self.is_muted:
            return False
        return self.muted_until is None or self.muted_until > timezone.now()

    def __str__(self) -> str:
        return f"{self.user.username} in {self.chat_id} ({self.status})"
