"""
Who may see, reply to, quote, repost, share, edit and delete a post.

- Club posts (and every reply in their threads, which copy `club`) follow
  the club: members of private clubs, everyone for public clubs.
- Personal posts follow the author's profile privacy.
- Reposts are pointers: you act on the post they re-share, never on them.
- Content from a private account or a non-public club can't be quoted or
  reposted by others, because that would show it to people who can't see it.
"""
from __future__ import annotations

import re
from functools import cached_property
from typing import Any

from core.policies.base import Policy
from core.policies.decision import Decision

from apps.posts.models import Post, PostKind, ReplyPolicy


def _signed_in(user: Any) -> Any:
    return user if user is not None and getattr(user, "is_authenticated", False) else None


class PostPolicy(Policy[Any, Post]):

    @property
    def viewer(self):
        return _signed_in(self.actor)

    def is_author(self) -> bool:
        return self.viewer is not None and self.record.author_id == self.viewer.pk

    @cached_property
    def club_policy(self):
        from apps.clubs.policies.club import ClubPolicy
        return ClubPolicy(self.actor, self.record.club) if self.record.club_id else None

    @cached_property
    def root(self) -> Post:
        post = self.record
        return post.root if post.kind == PostKind.REPLY and post.root_id else post

    # ---- seeing ------------------------------------------------------

    def can_view(self) -> Decision:
        post = self.record
        if post.is_deleted:
            return Decision.deny("This post is unavailable.")
        if self.club_policy is not None:
            return self.club_policy.can_view()
        if post.author is None:
            return Decision.allow()
        from apps.accounts.policies.user import UserPolicy
        return UserPolicy(self.actor, post.author).can_view_posts()

    def is_hidden(self) -> bool:
        """Secret clubs' posts don't exist for outsiders (404, not 403)."""
        from apps.clubs.models import Visibility
        post = self.record
        return (post.club_id is not None and post.club.privacy == Visibility.SECRET
                and not self.can_view().allowed)

    def _is_public_content(self) -> bool:
        from apps.clubs.models import Visibility
        post = self.record
        if post.club_id:
            return post.club.privacy == Visibility.PUBLIC
        return post.author is not None and not post.author.is_private

    # ---- replying ----------------------------------------------------

    def can_reply(self) -> Decision:
        post = self.record
        if self.viewer is None:
            return Decision.deny("Sign in to reply.")
        if post.kind == PostKind.REPOST:
            return Decision.deny("Reply to the original post instead.")
        seen = self.can_view()
        if not seen.allowed:
            return seen
        if self.club_policy is not None:
            timed_out = self.club_policy.can_comment()
            if not timed_out.allowed:
                return timed_out

        root = self.root
        if self.viewer.pk == root.author_id:
            return Decision.allow()
        rule = root.reply_policy
        if rule == ReplyPolicy.EVERYONE:
            return Decision.allow()
        if rule == ReplyPolicy.MEMBERS:
            if self.club_policy is None or self.club_policy.is_member:
                return Decision.allow()
            return Decision.deny("Only club members can reply to this post.")
        if rule == ReplyPolicy.FOLLOWING:
            from apps.connections.models import Follow
            if root.author_id and Follow.is_following(root.author, self.viewer):
                return Decision.allow()
            return Decision.deny("Only people the author follows can reply.")
        if rule == ReplyPolicy.MENTIONED:
            handle = re.escape(self.viewer.username)
            if re.search(rf"(?<![\w@])@{handle}\b", root.content or "", re.IGNORECASE):
                return Decision.allow()
            return Decision.deny("Only people mentioned in the post can reply.")
        return Decision.allow()

    # ---- re-sharing --------------------------------------------------

    def _can_reshare(self, verb: str) -> Decision:
        post = self.record
        if self.viewer is None:
            return Decision.deny(f"Sign in to {verb}.")
        if post.kind == PostKind.REPOST:
            return Decision.deny(f"{verb.capitalize()} the original post instead.")
        seen = self.can_view()
        if not seen.allowed:
            return seen
        if not self.is_author() and not self._is_public_content():
            return Decision.deny(f"Posts from private accounts and private clubs can't be {verb}ed.")
        return Decision.allow()

    def can_quote(self) -> Decision:
        return self._can_reshare("quote")

    def can_repost(self) -> Decision:
        return self._can_reshare("repost")

    def can_share(self) -> Decision:
        """Send in a chat or copy the link. Allowed for anything you can see:
        each reader's own access is checked again when the card is shown."""
        if self.viewer is None:
            return Decision.deny("Sign in to share.")
        return self.can_view()

    def can_like(self) -> Decision:
        if self.viewer is None:
            return Decision.deny("Sign in to like posts.")
        if self.record.kind == PostKind.REPOST:
            return Decision.deny("Like the original post instead.")
        return self.can_view()

    # ---- changing ----------------------------------------------------

    def can_edit(self) -> Decision:
        if not self.is_author():
            return Decision.deny("You can only edit your own posts.")
        if self.record.kind == PostKind.REPOST:
            return Decision.deny("Reposts can't be edited.")
        return Decision.allow()

    def can_moderate(self) -> Decision:
        """Remove someone else's club post (posts.manage, outranks the author)."""
        if self.club_policy is None:
            return Decision.deny("You can only delete your own posts.")
        return self.club_policy.can_moderate_post(self.record)

    def can_view_analytics(self) -> Decision:
        if self.is_author():
            return Decision.allow()
        if self.club_policy is not None and self.club_policy.can_manage_posts().allowed:
            return Decision.allow()
        return Decision.deny("Only the author can see this post's analytics.")
