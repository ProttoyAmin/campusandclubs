"""Connections use cases.

    follow_service   follow/unfollow, requests (accept/reject), followers lists
    block_service    block/unblock
    relationship     the viewer ↔ person state every action answers with
    notices          the notifications those changes send (via the Notifier)
"""
from .block_service import BlockService
from .follow_service import FollowService
from .relationship import Relationship

__all__ = ["BlockService", "FollowService", "Relationship"]
