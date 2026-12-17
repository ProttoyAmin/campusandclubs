"""
Role ranking.

A rank decides who can manage whom: a member may only edit, assign or
remove roles that rank strictly below their own highest role.

How a rank is calculated lives behind `RoleRanker`, so the algorithm can be
swapped (for example to Discord-style manual ordering with a `position`
column) by adding a ranker and changing `get_role_ranker()`. Callers only
ever compare `Rank` values and never look at how they were built.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Iterable

from django.db.models import IntegerField, Max, OuterRef, Q, QuerySet, Subquery, Sum, Value
from django.db.models.functions import Coalesce

if TYPE_CHECKING:
    from apps.clubs.models import Membership, Role


OWNER_RANK_VALUE = 2_147_483_647


@dataclass(frozen=True, order=True)
class Rank:
    """Comparable rank. Compared field by field: `top` first, then `total`."""
    top: int = 0
    total: int = 0

    @classmethod
    def lowest(cls) -> "Rank":
        return cls(0, 0)

    @classmethod
    def owner(cls) -> "Rank":
        """The club owner outranks every role. Kept within 32 bits so it is
        safe in SQL integer columns and as a JavaScript number."""
        return cls(OWNER_RANK_VALUE, OWNER_RANK_VALUE)


class RoleRanker(ABC):
    """Strategy that turns roles into comparable ranks."""

    #: Ordering for a queryset passed through `annotate()`. @everyone always
    #: comes last, whatever it grants.
    ordering: tuple[str, ...] = (
        "is_everyone", "-rank_top", "-rank_total", "name")

    @abstractmethod
    def annotate(self, queryset: QuerySet["Role"]) -> QuerySet["Role"]:
        """Add integer `rank_top` and `rank_total` annotations to each role."""

    def ranked(self, queryset: QuerySet["Role"]) -> QuerySet["Role"]:
        """Roles from highest to lowest rank."""
        return self.annotate(queryset).order_by(*self.ordering)

    def rank_of_role(self, role: "Role") -> Rank:
        top = getattr(role, "rank_top", None)
        total = getattr(role, "rank_total", None)
        if top is None or total is None:
            from apps.clubs.models import Role
            row = self.annotate(Role.objects.filter(pk=role.pk)).values_list(
                "rank_top", "rank_total").first()
            top, total = row or (0, 0)
        return Rank(top, total)

    def rank_of_membership(self, membership: "Membership") -> Rank:
        """A member ranks as high as their highest role."""
        if membership.is_owner:
            return Rank.owner()
        if not membership.is_active:
            return Rank.lowest()

        from apps.clubs.models import Role
        from apps.clubs.models.role_assignment import RoleScope
        # A unit role never lifts anyone's club-wide rank.
        rows = self.annotate(
            Role.objects.filter(
                Q(memberships=membership, scope__in=(RoleScope.CLUB, RoleScope.ANY)) | Q(
                    club_id=membership.club.id, is_everyone=True)
            ).distinct()
        ).values_list("rank_top", "rank_total")
        return max((Rank(top, total) for top, total in rows), default=Rank.lowest())

    def highest(self, ranks: Iterable[Rank]) -> Rank:
        return max(ranks, default=Rank.lowest())


class PermissionWeightRanker(RoleRanker):
    """
    A role ranks by the heaviest permission it grants (see
    PERMISSION_WEIGHTS); the sum of all its weights breaks ties.

    Using the max, not a count or a sum, means a pile of small permissions
    can never outrank one powerful permission such as `manage_club`.
    """

    def annotate(self, queryset: QuerySet["Role"]) -> QuerySet["Role"]:
        from apps.clubs.models import Role

        through = Role.permissions.through
        weights = through.objects.filter(
            role_id=OuterRef("pk")).values("role_id")

        top = weights.annotate(v=Max("clubpermission__weight")).values("v")
        total = weights.annotate(v=Sum("clubpermission__weight")).values("v")

        return queryset.annotate(
            rank_top=Coalesce(
                Subquery(top, output_field=IntegerField()), Value(0)),
            rank_total=Coalesce(
                Subquery(total, output_field=IntegerField()), Value(0)),
        )


_DEFAULT_RANKER: RoleRanker = PermissionWeightRanker()


def get_role_ranker() -> RoleRanker:
    """The one place that decides which ranking algorithm the app uses."""
    return _DEFAULT_RANKER
