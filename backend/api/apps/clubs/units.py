"""
Units: what a member may do inside one unit, and how they rank there.

The reach rule: a club-wide grant reaches every unit; a unit grant reaches
that unit and every unit under it; nothing reaches upward or sideways.

    permissions in U = club-wide permissions
                     + permissions of unit roles assigned in U or any unit above U
                       (only those that can be granted in a unit, and only
                       while their module is on)

    rank in U        = max(club-wide rank, best rank of unit roles held in U or above)

A unit role never lifts anyone's club-wide rank (see ranking.py), so a unit
lead can't act on a club admin who sits in their unit.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Iterable

from apps.clubs.permission_registry import REGISTRY, Scope, PermissionCodename as P, expand, is_available

if TYPE_CHECKING:
    from apps.clubs.models import ClubUnit, Membership, Role
    from apps.clubs.ranking import Rank

#: A unit can sit at most this many levels deep (top level = 1).
UNIT_MAX_DEPTH = 3


def ancestors(unit: "ClubUnit") -> list["ClubUnit"]:
    """`unit` and every unit above it, nearest first."""
    chain = []
    seen = set()
    current = unit
    while current is not None and current.pk not in seen:
        chain.append(current)
        seen.add(current.pk)
        current = current.parent
    return chain


def depth(unit: "ClubUnit") -> int:
    return len(ancestors(unit))


def descendant_ids(unit: "ClubUnit") -> set[int]:
    """Every unit under `unit` (not `unit` itself)."""
    from apps.clubs.models import ClubUnit
    found: set[int] = set()
    frontier = [unit.pk]
    while frontier:
        children = list(ClubUnit.objects.filter(parent_id__in=frontier)
                        .values_list("pk", flat=True))
        children = [c for c in children if c not in found]
        found.update(children)
        frontier = children
    return found


def subtree_height(unit: "ClubUnit") -> int:
    """Levels in `unit`'s subtree, `unit` included (a leaf is 1)."""
    from apps.clubs.models import ClubUnit
    height = 1
    frontier = [unit.pk]
    while True:
        frontier = list(ClubUnit.objects.filter(parent_id__in=frontier)
                        .values_list("pk", flat=True))
        if not frontier:
            return height
        height += 1


def _unit_codenames(codenames: Iterable[str], modules) -> frozenset[str]:
    """Granted codenames plus what they imply, kept only where they can be
    granted inside a unit and their module is on."""
    return frozenset(
        c for c in expand(codenames)
        if is_available(c, modules) and Scope.UNIT in REGISTRY[c].scopes
    )


def unit_grants(membership: "Membership") -> dict[int, frozenset[str]]:
    """unit id -> permissions the member's unit roles grant directly in that
    unit (not inherited yet). Only roles that can apply in a unit count."""
    from apps.clubs.models import RoleAssignment
    from apps.clubs.models.role_assignment import RoleScope
    from apps.clubs.modules import enabled_modules

    rows = (RoleAssignment.objects
            .filter(membership=membership, unit__isnull=False,
                    unit__archived_at__isnull=True,
                    role__scope__in=(RoleScope.UNIT, RoleScope.ANY))
            .values_list("unit_id", "role__permissions__codename"))
    raw: dict[int, set[str]] = {}
    for unit_id, codename in rows:
        raw.setdefault(unit_id, set())
        if codename:
            raw[unit_id].add(codename)
    modules = enabled_modules(membership.club)
    return {unit_id: _unit_codenames(codes, modules) for unit_id, codes in raw.items()}


def permissions_in(membership: "Membership | None", unit: "ClubUnit") -> frozenset[str]:
    """Everything `membership` may do inside `unit` (see the module docstring)."""
    from apps.clubs.modules import is_enabled
    from apps.clubs.permission_registry import Module

    if membership is None or not membership.is_active:
        return frozenset()
    club_level = membership.get_permission_codenames()
    if membership.is_owner or P.CLUB_ADMIN in club_level:
        return frozenset(club_level)
    if not is_enabled(unit.club, Module.UNITS) or unit.archived_at is not None:
        return frozenset(club_level)
    grants = unit_grants(membership)
    inherited: set[str] = set()
    for above in ancestors(unit):
        inherited |= grants.get(above.pk, frozenset())
    return frozenset(club_level) | frozenset(inherited)


def has_permission_in(membership: "Membership | None", unit: "ClubUnit", codename: str) -> bool:
    return str(codename) in permissions_in(membership, unit)


def permissions_by_unit(membership: "Membership | None", units: Iterable["ClubUnit"]) -> dict[int, list[str]]:
    """unit id -> the member's extra permissions there (beyond club-wide),
    inheritance applied. Units where they have nothing extra are left out."""
    if membership is None or not membership.is_active:
        return {}
    grants = unit_grants(membership)
    if not grants:
        return {}
    club_level = membership.get_permission_codenames()
    result: dict[int, list[str]] = {}
    for unit in units:
        if unit.archived_at is not None:
            continue
        extra: set[str] = set()
        for above in ancestors(unit):
            extra |= grants.get(above.pk, frozenset())
        extra -= set(club_level)
        if extra:
            result[unit.pk] = sorted(extra)
    return result


def rank_in(membership: "Membership", unit: "ClubUnit") -> "Rank":
    """How high `membership` ranks inside `unit`: their club-wide rank, or a
    unit role held in `unit` or above it, whichever is higher."""
    from apps.clubs.models import Role
    from apps.clubs.models.role_assignment import RoleScope
    from apps.clubs.ranking import get_role_ranker

    ranker = get_role_ranker()
    best = ranker.rank_of_membership(membership)
    if membership.is_owner or not membership.is_active:
        return best
    unit_ids = [u.pk for u in ancestors(unit)]
    roles = ranker.annotate(Role.objects.filter(
        assignments__membership=membership,
        assignments__unit_id__in=unit_ids,
        scope__in=(RoleScope.UNIT, RoleScope.ANY),
    ).distinct())
    for role in roles:
        best = max(best, ranker.rank_of_role(role))
    return best


def outranks_in(actor: "Membership", target: "Membership | Role", unit: "ClubUnit") -> bool:
    """Strictly higher than `target` inside `unit`."""
    from apps.clubs.models import Membership
    from apps.clubs.ranking import get_role_ranker
    if actor.is_owner:
        return not (isinstance(target, Membership) and target.is_owner)
    other = rank_in(target, unit) if isinstance(target, Membership) else get_role_ranker().rank_of_role(target)
    return rank_in(actor, unit) > other


def lead_role_for(club) -> "Role":
    """The club's Lead role: a unit role holding `unit.lead`. Created on
    first use for clubs that turned Units on without a preset."""
    from apps.clubs.models import ClubPermission, Role
    from apps.clubs.models.role_assignment import RoleScope
    role = (Role.objects.filter(club=club, scope__in=(RoleScope.UNIT, RoleScope.ANY),
                                permissions__codename=P.UNIT_LEAD)
            .order_by("pk").first())
    if role is None:
        role = Role.objects.create(club=club, name="Lead", color="#F59E0B", scope=RoleScope.UNIT)
        role.permissions.set(ClubPermission.objects.filter(codename=P.UNIT_LEAD))
    return role


def leads_of(units: Iterable["ClubUnit"]) -> dict[int, "Membership"]:
    """unit id -> the member holding a unit.lead role directly in that unit."""
    from apps.clubs.models import RoleAssignment
    unit_ids = [u.pk for u in units]
    rows = (RoleAssignment.objects
            .filter(unit_id__in=unit_ids, role__permissions__codename=P.UNIT_LEAD,
                    membership__left_at__isnull=True)
            .select_related("membership__user")
            .order_by("assigned_at"))
    leads: dict[int, "Membership"] = {}
    for row in rows:
        leads.setdefault(row.unit_id, row.membership)
    return leads
