"""The profiles a user has blocked (connections.Block), read for the
privacy settings. Blocking itself stays in the connections app."""
from __future__ import annotations

from typing import Any

from django.db.models import QuerySet

from core.repositories import BaseRepository

from ..models import User


def _block_model():
    from apps.connections.models import Block
    return Block


class BlockedProfileRepository(BaseRepository[Any]):

    @property
    def model(self):  # type: ignore[override]
        return _block_model()

    def blocked_by(self, user: User) -> QuerySet:
        return (
            _block_model().objects.filter(blocker=user)
            .select_related("blocked")
            .order_by("-created_at")
        )

    def unblock(self, user: User, blocked_id: Any) -> int:
        deleted, _ = _block_model().objects.filter(blocker=user, blocked_id=blocked_id).delete()
        return deleted
