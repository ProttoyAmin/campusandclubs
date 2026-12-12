"""Following, follow requests and followers.

Every change answers with the fresh Relationship so the client can update
its button without another request. Notifications go through notices.py.
"""
from __future__ import annotations

from typing import Any

from django.db import transaction
from django.db.models import QuerySet
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import NotFound

from apps.accounts.models import User
from core.services.base import BaseService

from ..models import Follow, FollowStatus
from ..policies import ConnectionPolicy
from ..repositories import BlockRepository, FollowRepository
from . import notices
from .relationship import Relationship


def get_user(user_id: Any) -> User:
    return get_object_or_404(User, pk=user_id)


class FollowService(BaseService[Follow, FollowRepository]):
    repository_class = FollowRepository

    # ---- reading ---------------------------------------------------------

    def relationship(self, user_id: Any) -> Relationship:
        return Relationship.between(self.require_actor(), get_user(user_id))

    def followers(self, user_id: Any, search: str | None = None) -> QuerySet[User]:
        target = self._visible(user_id)
        return self.repository.followers_of(target, search)

    def following(self, user_id: Any, search: str | None = None) -> QuerySet[User]:
        target = self._visible(user_id)
        return self.repository.following_of(target, search)

    def mutual(self, user_id: Any) -> QuerySet[User]:
        target = self._visible(user_id)
        return self.repository.mutual_followers(self.require_actor(), target)

    def suggestions(self) -> QuerySet[User]:
        me = self.require_actor()
        exclude = set(self.repository.following_ids(me).values_list("following_id", flat=True))
        exclude |= BlockRepository().related_ids(me)
        return self.repository.suggestions(me, exclude)

    def received_requests(self) -> QuerySet[Follow]:
        return self.repository.received_requests(self.require_actor())

    def sent_requests(self) -> QuerySet[Follow]:
        return self.repository.sent_requests(self.require_actor())

    # ---- me → them -------------------------------------------------------

    def follow(self, user_id: Any) -> Relationship:
        """Follow a public account, or send a request to a private one.
        Already following or requested: nothing changes."""
        me, target = self.require_actor(), get_user(user_id)
        self.authorize(ConnectionPolicy(me, target).can_follow())
        if self.repository.between(me, target) is None:
            pending = target.is_private
            with transaction.atomic():
                self.repository.create_follow(
                    me, target, FollowStatus.PENDING if pending else FollowStatus.ACCEPTED)
                (notices.requested if pending else notices.followed)(me, target)
        return Relationship.between(me, target)

    def unfollow(self, user_id: Any) -> Relationship:
        """Unfollow, or cancel a pending request."""
        me, target = self.require_actor(), get_user(user_id)
        self._end(self.repository.between(me, target))
        return Relationship.between(me, target)

    # ---- them → me -------------------------------------------------------

    def accept(self, user_id: Any) -> Relationship:
        me, requester = self.require_actor(), get_user(user_id)
        follow = self._pending_from(requester, me)
        with transaction.atomic():
            self.repository.accept(follow)
            notices.accepted(requester, me)
        return Relationship.between(me, requester)

    def reject(self, user_id: Any) -> Relationship:
        me, requester = self.require_actor(), get_user(user_id)
        self._end(self._pending_from(requester, me))
        return Relationship.between(me, requester)

    def accept_all(self) -> int:
        me = self.require_actor()
        rows = list(self.repository.all_received_requests(me).select_related("follower"))
        with transaction.atomic():
            for follow in rows:
                self.repository.accept(follow)
                notices.accepted(follow.follower, me)
        return len(rows)

    def remove_follower(self, user_id: Any) -> Relationship:
        """Stop someone following you (or drop their request)."""
        me, follower = self.require_actor(), get_user(user_id)
        follow = self.repository.between(follower, me)
        if follow is None:
            raise NotFound("This person doesn't follow you.")
        self._end(follow)
        return Relationship.between(me, follower)

    # ---- helpers ---------------------------------------------------------

    def _visible(self, user_id: Any) -> User:
        target = get_user(user_id)
        self.authorize(ConnectionPolicy(self.require_actor(), target).can_view_connections())
        return target

    def _pending_from(self, requester: User, me: User) -> Follow:
        follow = self.repository.between(requester, me)
        if follow is None or follow.status != FollowStatus.PENDING:
            raise NotFound("No pending follow request from this person.")
        return follow

    def _end(self, follow: Follow | None) -> None:
        if follow is None:
            return
        was_pending = follow.status == FollowStatus.PENDING
        follower, following = follow.follower, follow.following
        with transaction.atomic():
            self.repository.delete(follow)
            notices.ended(follower, following, was_pending=was_pending)
