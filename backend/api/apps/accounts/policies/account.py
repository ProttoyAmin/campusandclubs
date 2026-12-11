"""What a user may do to their own account as a whole: turn on two-factor,
deactivate it, delete it.

`actor` is the signed-in user, `record` the account. Rules return a
`Decision`; services call `self.authorize(...)` to turn a deny into a 403
carrying the reason.
"""
from __future__ import annotations

from typing import Any

from core.policies.base import Policy
from core.policies.decision import Decision

from ..models import User


class AccountPolicy(Policy[Any, User]):

    def _is_owner(self) -> bool:
        actor = self.actor
        return isinstance(actor, User) and actor.is_authenticated and actor.pk == self.record.pk

    def can_manage_security(self) -> Decision:
        """Two-factor, recovery codes: only on your own account."""
        if not self._is_owner():
            return Decision.deny("You can only change your own account.")
        return Decision.allow()

    def can_deactivate(self) -> Decision:
        if not self._is_owner():
            return Decision.deny("You can only deactivate your own account.")
        if self.record.deactivated_at is not None:
            return Decision.deny("This account is already deactivated.")
        return Decision.allow()

    def can_delete(self, owned_club_names: list[str] | None = None) -> Decision:
        """Deleting removes everything the account owns. Clubs have members,
        so the owner must hand them over (or delete them) first."""
        if not self._is_owner():
            return Decision.deny("You can only delete your own account.")
        if owned_club_names:
            names = ", ".join(owned_club_names[:3]) + ("…" if len(owned_club_names) > 3 else "")
            return Decision.deny(
                f"Transfer ownership of your clubs ({names}) or delete them before deleting your account."
            )
        return Decision.allow()
