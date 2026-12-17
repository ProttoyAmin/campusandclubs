"""
Posts: create (personal or club), reply, quote, repost, edit, delete, read.

Counts change through `counters` and notices through the notifier, both
inside this service, so every way of writing a post keeps them right.
"""
from __future__ import annotations

import logging
from typing import Any, Iterable

from django.db import IntegrityError, transaction
from django.db.models import QuerySet
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from apps.notifications.models.enums import NotificationVerb
from apps.notifications.services.notifier import notifier
from apps.posts.models import Post, PostKind, ReplyPolicy
from apps.posts.policies import PostPolicy
from apps.posts.repository import PostRepository
from apps.posts.services import counters
from core.services import BaseService

logger = logging.getLogger(__name__)

#: How deep replies nest before new replies attach to the deepest parent's
#: level (the thread view shows two levels inline either way).
MAX_DEPTH = 64


class PostService(BaseService[Post, PostRepository]):
    """
    Deleting: the author deletes their own post with no reason. Anyone else
    needs `posts.manage` in the post's club, must outrank the author, and
    must give a reason, which the author receives as a notification.
    """
    repository_class = PostRepository

    def policy_for(self, post: Post) -> PostPolicy:
        return PostPolicy(self.user, post)

    # ------------------------------------------------------------------ #
    # Reading
    # ------------------------------------------------------------------ #
    def list_posts(self) -> QuerySet[Post]:
        return self.repository.get_queryset()

    def get_visible(self, post_id: Any, *, include_deleted: bool = False) -> Post:
        """The post with everything a card needs, or 404/403."""
        post = self.repository.get_card(post_id, include_deleted=include_deleted)
        if post is None:
            raise NotFound("Post not found.")
        if not post.is_deleted:
            self.ensure_can_view(post)
        return post

    def ensure_can_view(self, post: Post) -> None:
        policy = self.policy_for(post)
        if policy.is_hidden():
            raise NotFound("Post not found.")
        self.authorize(policy.can_view(), "You can't see this post.")

    # ------------------------------------------------------------------ #
    # Creating
    # ------------------------------------------------------------------ #
    def create_posts(self, *, content, clubs, files=(), media_ids=(),
                     reply_policy: str | None = None, unit=None) -> list[Post]:
        """One post per target club (or one personal post), all sharing the
        same media. New files are stored once by MediaService; `media_ids`
        reuse the author's earlier uploads.

        `unit` (an id) files the post under one of the club's units; it needs
        exactly one club. "Create posts" inside that unit (a unit role or
        its lead) is enough there."""
        author = self.require_actor()
        unit_obj = None
        if unit:
            if len(clubs or []) != 1:
                raise ValidationError({"unit": "Pick exactly one club to post in a unit."})
            unit_obj = self.ensure_can_post_in_unit(clubs[0], unit)
        else:
            self.ensure_can_post_in(clubs)
        media = self._media_service()
        for file in files:
            media.validate_file(file)  # fail before anything is created

        with transaction.atomic():
            posts = [
                Post.objects.create(
                    author=author, club=club, unit=unit_obj, content=content or "",
                    reply_policy=reply_policy or (ReplyPolicy.MEMBERS if club else ReplyPolicy.EVERYONE),
                )
                for club in (clubs or [None])
            ]
            self._attach_media(posts, files, media_ids)
        return posts

    def reply(self, post: Post, *, content: str, files=(), media_ids=()) -> Post:
        """Reply to any post or reply. The reply joins the root's thread and club."""
        author = self.require_actor()
        policy = self.policy_for(post)
        if policy.is_hidden():
            raise NotFound("Post not found.")
        self.authorize(policy.can_reply())
        self._require_body(content, files, media_ids)
        root = policy.root

        with transaction.atomic():
            reply = Post.objects.create(
                author=author, kind=PostKind.REPLY,
                reply_to=post, root=root, depth=min(post.depth + 1, MAX_DEPTH),
                club_id=root.club_id, content=content or "",
                reply_policy=root.reply_policy,
            )
            self._attach_media([reply], files, media_ids)
            counters.bump(post.pk, "reply_count")

        if post.author_id:
            verb = NotificationVerb.REPLY if post.kind == PostKind.REPLY else NotificationVerb.COMMENT
            notifier.notify(recipient=post.author, verb=verb, actor=author, target=post)
        return reply

    def quote(self, post: Post, *, content: str, club=None, files=(), media_ids=()) -> Post:
        """A new post (personal, or in a club you can post in) that embeds `post`."""
        author = self.require_actor()
        self.authorize(self.policy_for(post).can_quote())
        if not (content or "").strip():
            raise ValidationError({"content": "Say something about the post you're quoting."})
        if club is not None:
            self.ensure_can_post_in([club])

        with transaction.atomic():
            quote = Post.objects.create(
                author=author, kind=PostKind.QUOTE, quote_of=post, club=club, content=content,
                reply_policy=ReplyPolicy.MEMBERS if club else ReplyPolicy.EVERYONE,
            )
            self._attach_media([quote], files, media_ids)
            counters.bump(post.pk, "quote_count")

        if post.author_id:
            notifier.notify(recipient=post.author, verb=NotificationVerb.QUOTE, actor=author, target=quote)
        return quote

    def repost(self, post: Post) -> tuple[Post, bool]:
        """Repost on your profile. Reposting twice returns the first one."""
        author = self.require_actor()
        self.authorize(self.policy_for(post).can_repost())
        existing = self.repository.user_repost(author, post)
        if existing is not None:
            return existing, False
        try:
            with transaction.atomic():
                repost = Post.objects.create(author=author, kind=PostKind.REPOST, repost_of=post)
                counters.bump(post.pk, "repost_count")
        except IntegrityError:  # a double click raced us
            return self.repository.user_repost(author, post), False
        if post.author_id:
            notifier.notify(recipient=post.author, verb=NotificationVerb.REPOST, actor=author, target=post)
        return repost, True

    def unrepost(self, post: Post) -> bool:
        author = self.require_actor()
        existing = self.repository.user_repost(author, post)
        if existing is None:
            return False
        with transaction.atomic():
            existing.soft_delete()
            counters.bump(post.pk, "repost_count", -1)
        if post.author_id:
            notifier.withdraw(recipient=post.author, verb=NotificationVerb.REPOST, actor=author, target=post)
        return True

    # ------------------------------------------------------------------ #
    # Editing and deleting
    # ------------------------------------------------------------------ #
    def edit(self, post: Post, *, content: str | None = None, reply_policy: str | None = None) -> Post:
        self.authorize(self.policy_for(post).can_edit())
        fields = ["updated_at"]
        if content is not None and content != post.content:
            if not content.strip() and not post.media.exists() and post.kind != PostKind.QUOTE:
                raise ValidationError({"content": "A post needs text or media."})
            post.content = content
            post.is_edited = True
            post.edited_at = timezone.now()
            fields += ["content", "is_edited", "edited_at"]
        if reply_policy is not None and post.kind != PostKind.REPLY:
            post.reply_policy = reply_policy
            fields.append("reply_policy")
        post.save(update_fields=fields)
        return post

    def soft_delete(self, instance: Post, *, reason: str | None = None) -> None:
        actor = self.require_actor()
        policy = self.policy_for(instance)

        if instance.author_id == actor.pk:
            self._delete(instance)
            return

        self.authorize(policy.can_moderate())
        reason = (reason or "").strip()
        if not reason:
            raise ValidationError({"reason": "Give a reason so the author knows why their post was removed."})
        self._delete(instance, by=actor, reason=reason)

        from apps.clubs.services.notifier import ClubNotifier
        ClubNotifier.post_removed(instance, actor, reason)
        logger.info("Post %s removed by moderator %s", instance.pk, actor.pk)

    def _delete(self, post: Post, *, by=None, reason: str | None = None) -> None:
        """Soft delete and undo what the post added to others' counts and
        notices. Replies stay (the deleted post shows as a tombstone)."""
        with transaction.atomic():
            post.soft_delete(by=by, reason=reason)
            if post.kind == PostKind.REPLY:
                counters.bump(post.reply_to_id, "reply_count", -1)
            elif post.kind == PostKind.QUOTE:
                counters.bump(post.quote_of_id, "quote_count", -1)
            elif post.kind == PostKind.REPOST:
                counters.bump(post.repost_of_id, "repost_count", -1)

        if post.kind == PostKind.REPLY and post.reply_to_id:
            parent = post.reply_to
            if parent and parent.author_id:
                verb = NotificationVerb.REPLY if parent.kind == PostKind.REPLY else NotificationVerb.COMMENT
                notifier.withdraw(recipient=parent.author, verb=verb, actor=post.author, target=parent)
        elif post.kind == PostKind.REPOST and post.repost_of_id and post.repost_of.author_id:
            notifier.withdraw(recipient=post.repost_of.author, verb=NotificationVerb.REPOST,
                              actor=post.author, target=post.repost_of)

    def remove_club_post(self, club, post_id, *, reason: str | None) -> Post:
        """DELETE /clubs/<pk>/posts/<post_id>/: same rules, scoped to the club."""
        post = self.list_posts().filter(club=club, pk=post_id).select_related("club", "author").first()
        if post is None:
            raise NotFound("Post not found.")
        self.soft_delete(post, reason=reason)
        return post

    # ------------------------------------------------------------------ #
    # Checks used by other apps
    # ------------------------------------------------------------------ #
    def ensure_can_post_in(self, clubs: Iterable[Any] | None) -> None:
        """posts.create (and not timed out) in every club the post goes to."""
        from apps.clubs.policies.club import ClubPolicy
        actor = self.require_actor()
        for club in clubs or []:
            self.authorize(ClubPolicy(actor, club).can_create_post())

    def ensure_can_post_in_unit(self, club, unit_id):
        """The unit (active, of this club, Units on), after checking the actor
        may post there: not timed out, and "Create posts" club-wide or in it."""
        from apps.clubs import units as unit_rules
        from apps.clubs.models import ClubUnit, Membership
        from apps.clubs.modules import is_enabled
        from apps.clubs.permission_registry import Module, PermissionCodename as P
        from apps.clubs.policies.club import ClubPolicy
        actor = self.require_actor()
        if not is_enabled(club, Module.UNITS):
            raise ValidationError({"unit": "Units are turned off for this club."})
        unit = ClubUnit.objects.filter(club=club, pk=unit_id, archived_at__isnull=True).first()
        if unit is None:
            raise ValidationError({"unit": "That unit doesn't exist in this club."})
        policy = ClubPolicy(actor, club)
        decision = policy.can_create_post()
        if decision.allowed:
            return unit
        if (blocked := policy._timeout_block()) is not None:
            self.authorize(blocked)
        member = Membership.objects.filter(club=club, user=actor, left_at__isnull=True).select_related("club").first()
        if member is None or not unit_rules.has_permission_in(member, unit, P.POSTS_CREATE):
            self.authorize(decision)
        return unit

    def ensure_can_comment_on(self, post: Post) -> None:
        self.authorize(self.policy_for(post).can_reply())

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    def _media_service(self):
        from apps.media.services import MediaService
        return MediaService(actor=self.require_actor())

    def _attach_media(self, posts: list[Post], files, media_ids) -> None:
        if not files and not media_ids:
            return
        from apps.media.models import MediaRole
        media = self._media_service()
        if media_ids:
            media.reuse(media_ids, targets=posts, role=MediaRole.POST)
        if files:
            media.upload_many(files, targets=posts, role=MediaRole.POST)

    @staticmethod
    def _require_body(content, files, media_ids) -> None:
        if not (content or "").strip() and not files and not media_ids:
            raise ValidationError({"content": "Write something or attach media."})
