"""Block rows: queries only."""
from __future__ import annotations

from django.db.models import Q

from apps.accounts.models import User
from core.repositories import BaseRepository

from ..models import Block


class BlockRepository(BaseRepository[Block]):
    model = Block

    def has_blocked(self, blocker: User, blocked: User) -> bool:
        return self.get_queryset().filter(blocker=blocker, blocked=blocked).exists()

    def either_way(self, a: User, b: User) -> bool:
        return self.get_queryset().filter(Q(blocker=a, blocked=b) | Q(blocker=b, blocked=a)).exists()

    def block(self, blocker: User, blocked: User) -> Block:
        # Block.save() also deletes follows both ways.
        return self.get_or_create(blocker=blocker, blocked=blocked)

    def unblock(self, blocker: User, blocked: User) -> int:
        deleted, _ = self.get_queryset().filter(blocker=blocker, blocked=blocked).delete()
        return deleted

    def related_ids(self, user: User) -> set:
        """Everyone this user blocked or was blocked by (ids)."""
        out = set(self.get_queryset().filter(blocker=user).values_list("blocked_id", flat=True))
        return out | set(self.get_queryset().filter(blocked=user).values_list("blocker_id", flat=True))
