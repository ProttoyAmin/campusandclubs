"""The viewer's relationship with one other person, as the UI needs it."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from apps.accounts.models import User

from ..models import Follow, FollowStatus
from ..repositories import BlockRepository, FollowRepository

# "none" · "requested" (pending) · "following" (accepted)
NONE, REQUESTED, FOLLOWING = "none", "requested", "following"


def _state(follow: Optional[Follow]) -> str:
    if follow is None:
        return NONE
    return FOLLOWING if follow.status == FollowStatus.ACCEPTED else REQUESTED


@dataclass(frozen=True)
class Relationship:
    user_id: object
    following: str       # me → them
    followed_by: str     # them → me
    is_mutual: bool
    is_blocked: bool     # I blocked them
    can_follow: bool

    @classmethod
    def between(cls, viewer: User, other: User) -> "Relationship":
        follows, blocks = FollowRepository(), BlockRepository()
        out = _state(follows.between(viewer, other))
        back = _state(follows.between(other, viewer))
        is_blocked = blocks.has_blocked(viewer, other)
        from ..policies import ConnectionPolicy
        return cls(
            user_id=other.pk,
            following=out,
            followed_by=back,
            is_mutual=out == FOLLOWING and back == FOLLOWING,
            is_blocked=is_blocked,
            can_follow=bool(ConnectionPolicy(viewer, other).can_follow()),
        )
