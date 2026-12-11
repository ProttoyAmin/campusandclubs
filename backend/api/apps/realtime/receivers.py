"""Cross-app signal receivers for realtime. Connected in RealtimeConfig.ready()."""
from __future__ import annotations

from django.dispatch import receiver

from apps.media.signals import media_ready


@receiver(media_ready, dispatch_uid="realtime.message_media_ready")
def message_media_ready(sender, media, **kwargs):
    """A chat message's attachment finished processing: re-send the message."""
    from .models import Message
    from .services import MessageService

    message_ids = {
        m.object_id for m in media
        if m.content_type.app_label == Message._meta.app_label
        and m.content_type.model == Message._meta.model_name
    }
    for message_id in message_ids:
        MessageService.on_media_ready(message_id)
