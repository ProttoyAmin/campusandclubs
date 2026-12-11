from django.conf import settings
from django.db import models
from .enums import ChatType
from typing import TYPE_CHECKING
from .message import Message
from core.ids import UUIDv7PrimaryKey

if TYPE_CHECKING:
    from django.db.models.fields.related_descriptors import RelatedManager


class Chat(models.Model):
    id = UUIDv7PrimaryKey()
    name = models.CharField(max_length=100, null=True, blank=True)
    club = models.ForeignKey("clubs.Club", on_delete=models.CASCADE, null=True, blank=True, related_name="chats")
    type = models.CharField(max_length=10, choices=ChatType.choices, default=ChatType.DIRECT)
    # Deprecated: pinning is per user (ChatParticipant.is_pinned). Kept to avoid a destructive migration.
    is_pinned = models.BooleanField(default=False)
    
    last_message_at = models.DateTimeField(null=True, blank=True, db_index=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    if TYPE_CHECKING:
        messages: RelatedManager["Message"]

    def __str__(self):
        if self.club:
            return f"Club Chat: {self.club.name}"
        if self.type == ChatType.DIRECT:
            return f"Direct Chat: {self.name}"
        return f"{self.type} Chat"