from functools import cached_property

from apps.clubs.dtos.decisions import Decision
from apps.clubs.models import Club, Membership
from apps.clubs.permission_registry import REGISTRY, PermissionCodename
from core.policies.base import ActorT, Policy, RecordT


class MembershipAwarePolicy(Policy[ActorT, RecordT]):
    """
    Base for policies whose answers depend on the actor's club membership.

    Every permission check goes through `require()` / `has_permission()`,
    which read the actor's membership (roles + @everyone, with implied
    permissions expanded). The club owner passes every check.
    """

    def get_club(self) -> Club | None:
        """The club the membership check applies to. Defaults to the record
        itself when it is a Club, or `record.club` (posts, events, roles...).
        Override when the club lives somewhere else."""
        record = self.record
        if isinstance(record, Club):
            return record
        club = getattr(record, "club", None)
        if club is None:
            raise NotImplementedError(
                f"{type(self).__name__} must implement get_club() for {type(record).__name__}"
            )
        return club

    @cached_property
    def club(self) -> Club | None:
        return self.get_club()

    @cached_property
    def membership(self) -> Membership | None:
        """The actor's active membership in the club, or None."""
        if not getattr(self.actor, "is_authenticated", False):
            return None
        return (
            Membership.objects
            .filter(user=self.actor, club=self.club, left_at__isnull=True)
            .select_related("primary_role", "club")
            .prefetch_related("roles")
            .first()
        )

    @property
    def is_owner(self) -> bool:
        club = self.club
        return bool(club and getattr(self.actor, "pk", None) == club.owner.id)

    @property
    def is_member(self) -> bool:
        return self.membership is not None

    def module_off(self, permission: PermissionCodename | str) -> str | None:
        """The label of the permission's module when that module is off for
        the club, else None. Applies to the owner too."""
        definition = REGISTRY.get(str(permission))
        if definition is None or definition.module is None or self.club is None:
            return None
        from apps.clubs.modules import is_enabled
        return None if is_enabled(self.club, definition.module) else definition.module.label

    def has_permission(self, permission: str) -> bool:
        if self.module_off(permission):
            return False
        if self.is_owner:
            return True
        return bool(self.membership and self.membership.has_permission(permission))

    def require(self, permission: PermissionCodename | str, reason: str | None = None) -> Decision:
        """Allowed for the owner, or a member holding `permission` (directly or
        implied). Refused for everyone while the permission's module is off."""
        module = self.module_off(permission)
        if module:
            return Decision(False, f"{module} is turned off for this club.")
        if self.is_owner:
            return Decision(True, "")
        if not self.is_member:
            return Decision(False, "You are not a member of this club.")
        if self.has_permission(permission):
            return Decision(True, "")
        definition = REGISTRY.get(str(permission))
        label = definition.label if definition else str(permission)
        return Decision(False, reason or f'You need the "{label}" permission to do this.')

    def has_active_permissions(self) -> bool:
        """Whether a role assigned to the actor (not @everyone) grants anything."""
        return bool(self.membership and self.membership.has_assigned_permissions())
