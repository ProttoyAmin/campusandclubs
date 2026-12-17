from __future__ import annotations

from typing import TYPE_CHECKING

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.query import QuerySet

from apps.accounts.models import User
from apps.clubs.models.club import Club
from apps.clubs.models.permission import ClubPermission
from apps.clubs.models.role_assignment import RoleScope

if TYPE_CHECKING:
    from apps.clubs.ranking import Rank


class Role(models.Model):
    """
    A named, coloured bundle of club permissions (like a Discord role).

    Roles are where permissions are granted. They are never checked
    directly: permission checks always go through `Membership.has_permission`,
    which combines all of a member's roles plus the club's @everyone role.
    """
    DEFAULT_ROLE = 'Admin'
    DEFAULT_COLOR = "#8F2811"
    EVERYONE_ROLE_NAME = "@everyone"
    EVERYONE_COLOR = "#99AAB5"

    club = models.ForeignKey(
        Club, on_delete=models.CASCADE, related_name='roles')
    name = models.CharField(
        max_length=50, help_text="Role name (e.g., Member, Moderator, Admin)")

    permissions = models.ManyToManyField(
        ClubPermission,
        blank=True,
        related_name="roles",
    )

    is_default = models.BooleanField(
        default=False,
        help_text="Is this a default role (e.g., Member role for new joiners)"
    )
    is_everyone = models.BooleanField(
        default=False,
        help_text=(
            "The club's @everyone role. Every active member has it implicitly "
            "(it is never assigned), it can't be deleted, and it always ranks lowest."
        ),
    )
    color = models.CharField(
        max_length=9,
        blank=True,
        null=True,
        help_text="Hex color code for role display (e.g., #FF5733)"
    )

    #: Where this role may be granted (RoleScope): club-wide, inside a unit,
    #: or either. Every role is club-wide until units are switched on.
    scope = models.CharField(
        max_length=8,
        choices=RoleScope.choices,
        default=RoleScope.CLUB,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['club', 'name'],
                name='unique_role_name_per_club',
                condition=models.Q(name__isnull=False)
            ),
            models.UniqueConstraint(
                fields=['club'],
                condition=models.Q(is_everyone=True),
                name='one_everyone_role_per_club',
            ),
        ]
        ordering = ['name']
        indexes = [
            models.Index(fields=['club', 'name']),
            models.Index(fields=['club', 'is_default']),
        ]

    def clean(self):
        """Validate that role name is case-insensitive unique within club"""
        if self.name:
            existing = Role.objects.filter(
                club=self.club,
                name__iexact=self.name
            ).exclude(id=self.id)

            if existing.exists():
                raise ValidationError(
                    f'A role with name "{self.name}" already exists in this club.'
                )

    def __str__(self):
        return f"{self.name} ({self.club.name})"

    @property
    def rank(self) -> "Rank":
        """This role's rank under the app's current ranking algorithm."""
        from apps.clubs.ranking import get_role_ranker
        return get_role_ranker().rank_of_role(self)

    def has_permission(self, permission_name: str) -> bool:
        """Whether this role grants a permission. For display/editing only:
        authorization must use `Membership.has_permission`."""
        return self.permissions.filter(codename=permission_name).exists()

    def get_all_permissions(self) -> QuerySet:
        """Codenames this role grants, lightest first."""
        return self.permissions.order_by('weight').values_list('codename', flat=True)

    @property
    def users(self) -> QuerySet[User]:
        """Get all users who have this role"""
        if self.is_everyone:
            return User.objects.filter(
                club_memberships__club=self.club,
                club_memberships__left_at__isnull=True,
            ).distinct()
        return User.objects.filter(
            club_memberships__club=self.club,
            club_memberships__roles=self
        ).distinct()

    def user_count(self):
        return self.users.count()
