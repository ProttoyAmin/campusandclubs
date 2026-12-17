"""Users as people see them: profiles, discovery, and what they belong to.

Every visibility rule comes from UserPolicy here, so views never check a
policy themselves; they ask this service and render what it returns.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Optional, TypedDict

from django.db.models import QuerySet
from rest_framework.exceptions import NotFound, ValidationError

from core.mixins import PolicyMixin
from core.services import BaseService

from ..models import User
from ..policies import UserPolicy
from ..repositories import UserRepository

logger = logging.getLogger(__name__)

SEARCH_MIN_LENGTH = 2


class ProfileChanges(TypedDict, total=False):
    """What a user may change on their own profile (PATCH accounts/me/)."""
    name: Optional[str]
    bio: Optional[str]
    gender: Optional[str]
    location: Optional[str]
    website: Optional[str]
    date_of_birth: Any


@dataclass(frozen=True)
class ProfileView:
    """A profile and whether the viewer may see all of it. When `full` is
    False the view renders the private preview instead."""
    user: User
    full: bool
    reason: str = ""


class UserService(PolicyMixin[UserPolicy, User], BaseService[User, UserRepository]):
    repository_class = UserRepository
    policy_class = UserPolicy

    def _profile(self, **lookup: Any) -> User:
        user = self.repository.get_profile(**lookup)
        if user is None:
            raise NotFound("User not found.")
        return user

    # ---- own profile -------------------------------------------------------

    def get_me(self) -> User:
        return self._profile(pk=self.require_actor().pk)

    def update_me(self, changes: ProfileChanges) -> User:
        me = self.require_actor()
        self.authorize(self.policy_for(me).can_edit_profile())
        self.repository.update_profile(me, **changes)
        return self.get_me()

    def set_avatar(self, file: Any) -> User:
        """Upload a new profile photo through the media service. Older photos
        stay in the media table (reusable); the newest ready one is shown."""
        from apps.media.models.enums import MediaRole
        from apps.media.services.media_service import MediaService

        me = self.require_actor()
        self.authorize(self.policy_for(me).can_edit_profile())
        if not (getattr(file, "content_type", "") or "").startswith("image/"):
            raise ValidationError({"file": "Choose an image (JPEG, PNG, GIF or WebP)."})
        MediaService(actor=me).upload(file, targets=me, role=MediaRole.AVATAR)
        return self.get_me()

    def remove_avatar(self) -> User:
        """Go back to the initial-letter placeholder. The files are kept."""
        from apps.media.models.enums import MediaRole
        from apps.media.services.media_service import MediaService

        me = self.require_actor()
        self.authorize(self.policy_for(me).can_edit_profile())
        MediaService(actor=me).remove_role(me, MediaRole.AVATAR)
        return self.get_me()

    # ---- other people -------------------------------------------------------

    def get_profile(self, username: str) -> ProfileView:
        user = self._profile(username=username)
        if user.deactivated_at is not None and user.pk != getattr(self.user, "pk", None):
            raise NotFound("User not found.")  # a disabled account is hidden entirely
        decision = self.policy_for(user).can_view_profile()
        return ProfileView(user=user, full=bool(decision), reason=getattr(decision, "reason", ""))

    def list_users(self) -> QuerySet[User]:
        self.require_actor()
        return self.repository.discoverable(self.user).order_by("username")

    def search(self, query: str) -> QuerySet[User]:
        self.require_actor()
        query = (query or "").strip()
        if len(query) < SEARCH_MIN_LENGTH:
            raise ValidationError({"q": [f"Type at least {SEARCH_MIN_LENGTH} characters."]})
        return self.repository.search(query, self.user)

    def posts_of(self, user_id: Any, media: str | None = None) -> QuerySet:
        """A user's own (non-club) posts, newest first, if the viewer may see them."""

        user = self.repository.get_or_none(pk=user_id)
        if user is None:
            raise NotFound("User not found.")
        self.authorize(self.policy_for(user).can_view_posts(), "You can't see this user's posts.")

        from apps.posts.repository import PostRepository
        repo = PostRepository()
        # Posts, quotes and reposts (replies have their own tab later).
        posts = repo.roots_by(user)
        if media is not None:
            if media.lower() == "true":
                posts = posts.filter(media__isnull=False).distinct()
            elif media.lower() == "false":
                posts = posts.filter(media__isnull=True)
        return repo.cards(posts.order_by("-created_at"))

    def clubs_of(self, username: str) -> tuple[User, QuerySet]:
        """Active clubs a user is a member of, if the viewer may see them."""
        from apps.clubs.models import Club, ClubStatus

        user = self.repository.get_or_none(username=username)
        if user is None:
            raise NotFound("User not found.")
        self.authorize(self.policy_for(user).can_view_clubs(), "You can't see this user's clubs.")

        clubs = Club.objects.filter(
            memberships__user=user, memberships__left_at__isnull=True, status=ClubStatus.ACTIVE,
        ).distinct()
        return user, clubs

    # ---- what I belong to ---------------------------------------------------

    def my_memberships(self) -> QuerySet:
        from apps.clubs.models import Membership

        return Membership.objects.filter(user=self.require_actor(), left_at__isnull=True).select_related("club")

    def my_affiliations(self) -> QuerySet:
        from apps.institutes.models import InstituteAffiliate

        return InstituteAffiliate.objects.filter(user=self.require_actor()).select_related("institute")
