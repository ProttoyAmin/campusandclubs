"""Likes on posts, stored as interactions.Like (one row per user and post)."""
from __future__ import annotations

from typing import Any

from django.contrib.contenttypes.models import ContentType
from django.db import IntegrityError, transaction
from django.db.models import QuerySet

from apps.interactions.models import Like
from apps.posts.models import Post
from apps.posts.services.post_service import PostService


class LikeService(PostService):
    """like_count and the notice follow the Like rows themselves (posts and
    notifications signals), so the old /activities/likes/toggle/ endpoint
    keeps counts right too."""

    def _ct(self) -> ContentType:
        return ContentType.objects.get_for_model(Post)

    def like(self, post: Post) -> bool:
        """True when a new like was made (liking twice is a no-op)."""
        user = self.require_actor()
        self.authorize(self.policy_for(post).can_like())
        try:
            with transaction.atomic():
                _, created = Like.objects.get_or_create(user=user, content_type=self._ct(), object_id=post.pk)
        except IntegrityError:
            created = False
        return created

    def unlike(self, post: Post) -> bool:
        user = self.require_actor()
        with transaction.atomic():
            like = Like.objects.filter(user=user, content_type=self._ct(), object_id=post.pk).first()
            if like is None:
                return False
            like.delete()  # signals: like_count -1, notice withdrawn
        return True

    def toggle(self, post: Post) -> bool:
        """Old endpoint: returns the new state."""
        user = self.require_actor()
        exists = Like.objects.filter(user=user, content_type=self._ct(), object_id=post.pk).exists()
        if exists:
            self.unlike(post)
            return False
        self.like(post)
        return True

    def likers(self, post: Post) -> QuerySet[Any]:
        """People who liked the post, newest first."""
        from apps.accounts.models import User
        self.ensure_can_view(post)
        return User.objects.filter(
            likes__content_type=self._ct(), likes__object_id=post.pk,
            deactivated_at__isnull=True,
        ).order_by("-likes__created_at")
