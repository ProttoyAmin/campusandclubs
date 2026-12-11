"""Who may see or change a user's profile.

`actor` is the viewer (a User, or AnonymousUser for visitors), `record` is
the profile owner. Every rule returns a `Decision`, which is truthy when
allowed, so `if policy.can_view_profile():` keeps working and services can
`self.authorize(policy.can_view_profile())` to raise a 403 with the reason.
"""
from __future__ import annotations

from typing import Any

from core.policies.base import Policy
from core.policies.decision import Decision

from ..models import User


class UserPolicy(Policy[Any, User]):

    # ---- facts -----------------------------------------------------------

    @property
    def viewer(self) -> User | None:
        actor = self.actor
        if isinstance(actor, User) and actor.is_authenticated:
            return actor
        return None

    def is_self(self) -> bool:
        viewer = self.viewer
        return viewer is not None and viewer.pk == self.record.pk

    def _blocked(self) -> bool:
        from apps.connections.models import Block
        return Block.has_blocked_each_other(self.record, self.viewer)

    def _follows(self) -> bool:
        from apps.connections.models import Follow
        return Follow.is_following(self.viewer, self.record)

    # ---- rules -------------------------------------------------------------

    def can_view_profile(self, viewer: Any = None) -> Decision:
        """Own profile: yes. Blocked either way: no. Public: yes. Private:
        only accepted followers. (`viewer` is ignored; kept for old callers.)"""
        if self.is_self():
            return Decision.allow()
        if self.record.deactivated_at is not None:
            return Decision.deny("This account isn't available.")
        if self.viewer is None:
            return Decision.allow() if not self.record.is_private else Decision.deny("This profile is private.")
        if self._blocked():
            return Decision.deny("This profile is unavailable.")
        if not self.record.is_private or self._follows():
            return Decision.allow()
        return Decision.deny("This profile is private.")

    def can_view_posts(self, viewer: Any = None) -> Decision:
        return self.can_view_profile()

    def can_view_clubs(self) -> Decision:
        return self.can_view_profile()

    def can_view_private_fields(self) -> Decision:
        """Emails, preferences, birthday, last login: the owner only."""
        return Decision.allow() if self.is_self() else Decision.deny("Only the account owner can see this.")

    def can_see_online_status(self) -> Decision:
        """Online/away/dnd: hidden when the owner turned off "show online status"."""
        if self.is_self():
            return Decision.allow()
        preference = getattr(self.record, "preferences", None)
        if preference is not None and not preference.show_active_status:
            return Decision.deny("This user hides their online status.")
        return Decision.allow()

    def can_edit_profile(self) -> Decision:
        return Decision.allow() if self.is_self() else Decision.deny("You can only edit your own profile.")
