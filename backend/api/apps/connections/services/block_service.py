"""Blocking. A block removes follows and requests both ways (Block.save)."""
from __future__ import annotations

from typing import Any

from django.db import transaction
from rest_framework.exceptions import NotFound

from core.services.base import BaseService

from ..models import Block, FollowStatus
from ..policies import ConnectionPolicy
from ..repositories import BlockRepository, FollowRepository
from . import notices
from .follow_service import get_user
from .relationship import Relationship


class BlockService(BaseService[Block, BlockRepository]):
    repository_class = BlockRepository

    def block(self, user_id: Any) -> Relationship:
        me, target = self.require_actor(), get_user(user_id)
        self.authorize(ConnectionPolicy(me, target).can_block())
        follows = list(FollowRepository().pairs_between(me, target).select_related("follower", "following"))
        with transaction.atomic():
            self.repository.block(me, target)
            for f in follows:  # already deleted by Block.save(); withdraw their notices
                notices.ended(f.follower, f.following, was_pending=f.status == FollowStatus.PENDING)
        return Relationship.between(me, target)

    def unblock(self, user_id: Any) -> Relationship:
        me, target = self.require_actor(), get_user(user_id)
        if not self.repository.unblock(me, target):
            raise NotFound("You haven't blocked this account.")
        return Relationship.between(me, target)
