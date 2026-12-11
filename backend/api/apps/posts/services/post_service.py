from django.db.models import QuerySet
from rest_framework.exceptions import PermissionDenied, ValidationError

import logging

from core.services import BaseService
from apps.posts.repository import PostRepository
from apps.posts.models import Post

logger = logging.getLogger(__name__)


class PostService(BaseService[Post, PostRepository]):
    """
    Post service class.

    Deleting: the author deletes their own post with no reason. Anyone else
    needs `posts.manage` in the post's club, must outrank the author, and
    must give a reason, which the author receives as a notification.
    """
    repository_class = PostRepository

    def list_posts(self) -> QuerySet[Post]:
        return self.repository.get_queryset().filter(deleted_at__isnull=True)

    def ensure_can_view(self, post: Post) -> None:
        """Can the actor (maybe a visitor) see this post, its comments and likes?
        Club posts follow the club (secret clubs 404 for outsiders, private
        clubs 403); personal posts follow the author's profile privacy."""
        from rest_framework.exceptions import NotFound
        from apps.clubs.models import Visibility
        from apps.clubs.policies.club import ClubPolicy
        from apps.accounts.policies.user import UserPolicy

        viewer = self.user
        if post.club_id:
            decision = ClubPolicy(viewer, post.club).can_view()
            if not decision.allowed and post.club.privacy == Visibility.SECRET:
                raise NotFound("Post not found.")
            self.authorize(decision, "This is a private club. Join to view its posts.")
            return
        if not UserPolicy(viewer, post.author).can_view_posts(viewer=viewer):
            raise PermissionDenied("This account is private.")

    def create_posts(self, *, content, clubs, files=(), media_ids=()) -> list[Post]:
        """One post per target club (or one personal post), all sharing the
        same media. New files are stored once by MediaService; `media_ids`
        reuse the author's earlier uploads."""
        from django.db import transaction
        from apps.media.models import MediaRole
        from apps.media.services import MediaService

        author = self.require_actor()
        self.ensure_can_post_in(clubs)
        media = MediaService(actor=author)
        for file in files:
            media.validate_file(file)  # fail before anything is created

        with transaction.atomic():
            posts = [
                Post.objects.create(author=author, club=club, content=content)
                for club in (clubs or [None])
            ]
            if media_ids:
                media.reuse(media_ids, targets=posts, role=MediaRole.POST)
            if files:
                media.upload_many(files, targets=posts, role=MediaRole.POST)
        return posts

    def ensure_can_post_in(self, clubs) -> None:
        """posts.create (and not timed out) in every club the post goes to."""
        from apps.clubs.policies.club import ClubPolicy
        actor = self.require_actor()
        for club in clubs or []:
            self.authorize(ClubPolicy(actor, club).can_create_post())

    def ensure_can_comment_on(self, post: Post) -> None:
        """Comments on a club post are blocked while timed out in that club."""
        from apps.clubs.policies.club import ClubPolicy
        if post.club_id:
            self.authorize(ClubPolicy(self.require_actor(), post.club).can_comment())

    def soft_delete(self, instance: Post, *, reason: str | None = None) -> None:
        actor = self.require_actor()

        if instance.author_id == actor.pk:
            return self.repository.soft_delete(instance)

        if instance.club_id is None:
            raise PermissionDenied("You can only delete your own posts.")

        from apps.clubs.policies.club import ClubPolicy
        self.authorize(ClubPolicy(actor, instance.club).can_moderate_post(instance))

        reason = (reason or "").strip()
        if not reason:
            raise ValidationError({"reason": "Give a reason so the author knows why their post was removed."})

        instance.soft_delete(by=actor, reason=reason)

        from apps.clubs.services.notifier import ClubNotifier
        ClubNotifier.post_removed(instance, actor, reason)
        logger.info("Post %s removed by moderator %s", instance.pk, actor.pk)

    def remove_club_post(self, club, post_id, *, reason: str | None) -> Post:
        """DELETE /clubs/<pk>/posts/<post_id>/: same rules, scoped to the club."""
        from rest_framework.exceptions import NotFound
        post = self.list_posts().filter(club=club, pk=post_id).select_related("club", "author").first()
        if post is None:
            raise NotFound("Post not found.")
        self.soft_delete(post, reason=reason)
        return post
