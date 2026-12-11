"""Read helpers for media attached to a model (clubs, users, posts)."""
from __future__ import annotations

from typing import Any

from apps.media.models import Media
from apps.media.models.enums import MediaStatus


def current_media(obj: Any, role: str) -> Media | None:
    """The newest live, ready media of ``role`` on ``obj`` (e.g. the current
    avatar). Older uploads stay in the table so they can be reused."""
    return (
        obj.media.filter(role=role, removed_at__isnull=True, status=MediaStatus.READY)
        .order_by("-uploaded_at", "-id")
        .first()
    )


def current_media_url(obj: Any, role: str) -> str | None:
    media = current_media(obj, role)
    return media.delivery_url if media else None
