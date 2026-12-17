from apps.clubs.models.enums import JoinMethod
from typing import TYPE_CHECKING
from django.db import models
from django.db.models import Q, QuerySet
from django.conf import settings

from apps.clubs.models.club import Club
from apps.clubs.models.role import Role
from apps.clubs.models.permission import ClubPermission, PermissionCodename

if TYPE_CHECKING:
    from apps.accounts.models import User
    from apps.clubs.ranking import Rank
    from django.db.models.fields.related_descriptors import RelatedManager


class Membership(models.Model):
    """
    Now supports multiple roles per user through a ManyToMany relationship
    """
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='club_memberships'
    )
    club = models.ForeignKey(
        Club,
        on_delete=models.CASCADE,
        related_name='memberships'
    )
    # CHANGE: Changed from ForeignKey to ManyToManyField
    roles = models.ManyToManyField(
        Role,
        related_name='memberships',
        blank=True,
        help_text="User's roles in the club"
    )

    units = models.ManyToManyField(
        "clubs.ClubUnit",
        through="clubs.UnitMembership",
        related_name="members",
        blank=True,
    )

    application = models.OneToOneField(
        "clubs.MembershipApplication",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="membership",
    )

    joined_method = models.CharField(
        max_length=20,
        choices=JoinMethod.choices,
        default=JoinMethod.UNKNOWN,
        help_text="Method by which the user joined the club"
    )

    joined_at = models.DateTimeField(auto_now_add=True)
    left_at = models.DateTimeField(null=True, blank=True)

    # Add a primary field to mark which role is primary/display
    primary_role = models.ForeignKey(
        Role,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='primary_for_memberships',
        help_text="Primary/display role for this membership"
    )

    class Meta:
        unique_together = ('user', 'club')
        indexes = [
            models.Index(fields=['user', 'club']),
        ]

    if TYPE_CHECKING:
        users: RelatedManager["User"]

    def __str__(self) -> str:
        role_names = ", ".join([role.name for role in self.roles.all()])
        return f"{self.user.username} in {self.club.name} ({role_names})"

    @property
    def role_names(self):
        """Get list of role names"""
        return [{
            'name': role.name,
            'color': role.color,
        } for role in self.roles.all()]

    @property
    def role_colors(self):
        """Get list of role names"""
        return [role.color for role in self.roles.all()]

    @property
    def display_role(self):
        """Get primary role or first role"""
        if self.primary_role:
            return self.primary_role
        return self.roles.first()

    # ------------------------------------------------------------------
    # Permissions
    #
    # Membership is the single place permissions are checked. They are not
    # stored on the membership: they are the union of the member's roles
    # plus the club's @everyone role, read in one query. A permission that
    # appears on several roles is simply counted once.
    # ------------------------------------------------------------------

    @property
    def is_active(self) -> bool:
        return self.left_at is None

    @property
    def is_owner(self) -> bool:
        return self.club.owner_id == self.user_id

    def permission_queryset(self, *, include_everyone: bool = True) -> QuerySet[ClubPermission]:
        """Permissions granted club-wide to this member by their roles (owner
        bypass not applied). Unit-scoped roles only count inside their unit."""
        from apps.clubs.models.role_assignment import RoleScope
        grants = Q(roles__memberships=self, roles__scope__in=(RoleScope.CLUB, RoleScope.ANY))
        if include_everyone:
            grants |= Q(roles__club_id=self.club_id, roles__is_everyone=True)
        return ClubPermission.objects.filter(grants).distinct()

    def get_permission_codenames(self) -> frozenset[str]:
        """Every permission codename this member has, including the ones their
        granted permissions imply (see permission_registry). Cached on the
        instance; call `refresh_permissions()` after changing roles."""
        cached = getattr(self, "_permission_codenames", None)
        if cached is not None:
            return cached

        from apps.clubs.modules import enabled_modules
        from apps.clubs.permission_registry import club_level, expand, is_available

        if not self.is_active:
            codenames: frozenset[str] = frozenset()
        elif self.is_owner:
            modules = enabled_modules(self.club)
            codenames = frozenset(c for c in PermissionCodename.values if is_available(c, modules))
        else:
            # Club-wide permissions only: a module that is off grants nothing,
            # and unit-only permissions (unit.lead) never count club-wide.
            codenames = club_level(
                expand(self.permission_queryset().values_list("codename", flat=True)),
                enabled_modules(self.club),
            )

        self._permission_codenames = codenames
        return codenames

    def refresh_permissions(self) -> None:
        self.__dict__.pop("_permission_codenames", None)

    def has_permission(self, permission_name: str) -> bool:
        """The one permission check for club members."""
        return str(permission_name) in self.get_permission_codenames()

    def has_any_permission(self, *permission_names: str) -> bool:
        codenames = self.get_permission_codenames()
        return any(str(name) in codenames for name in permission_names)

    def has_assigned_permissions(self) -> bool:
        """Whether any role assigned to this member (not @everyone) grants something."""
        return self.permission_queryset(include_everyone=False).exists()

    def user_permissions(self) -> list[str]:
        """Sorted list of this member's permission codenames."""
        return sorted(self.get_permission_codenames())

    @property
    def rank(self) -> "Rank":
        """This member's rank: as high as their highest role."""
        from apps.clubs.ranking import get_role_ranker
        return get_role_ranker().rank_of_membership(self)

    def outranks(self, other: "Membership | Role") -> bool:
        """Strictly higher rank than another member or a role."""
        from apps.clubs.ranking import get_role_ranker
        ranker = get_role_ranker()
        other_rank = (
            ranker.rank_of_membership(other) if isinstance(other, Membership)
            else ranker.rank_of_role(other)
        )
        return self.rank > other_rank

    def add_role(self, role, set_as_primary=False):
        """Add a role to this membership"""
        self.roles.add(role)
        self.refresh_permissions()
        if set_as_primary or not self.primary_role:
            self.primary_role = role
            self.save()

    def remove_role(self, role):
        """Remove a role from this membership"""
        self.roles.remove(role)
        self.refresh_permissions()
        if self.primary_role == role:
            # Set new primary role
            new_primary = self.roles.first()
            self.primary_role = new_primary
            self.save()

    def set_primary_role(self, role):
        """Set a specific role as primary"""
        if role in self.roles.all():
            self.primary_role = role
            self.save()
            return True
        return False
