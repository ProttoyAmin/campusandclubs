"""
Units (departments, teams...): the tree, its members, leads and unit roles.

Who may do what (see apps/clubs/units.py for the reach and rank rules):

    see units and their members      any member
    create, rename, move, archive    units.manage (Administrator only)
    add or remove members            units.assign, or members.manage in that unit
    set or clear the lead            units.manage or units.assign
    give or take a unit role         roles.assign / units.assign club-wide,
                                     or roles.assign in that unit; the role
                                     and the member must rank below you there

Every endpoint answers 404 while the club's Units module is off.
"""
from __future__ import annotations

from typing import Iterable, Optional

from django.db import transaction
from django.db.models import Count, Q, QuerySet
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from apps.accounts.models import User
from apps.clubs import units as unit_rules
from apps.clubs.models import Club, ClubUnit, Membership, UnitMembership, Role, RoleAssignment
from apps.clubs.models.role_assignment import RoleScope
from apps.clubs.modules import is_enabled, preferences_of
from apps.clubs.permission_registry import Module, PermissionCodename as P
from apps.clubs.policies.club import ClubPolicy
from apps.clubs.repositories.club.club_repo import ClubRepository
from core.mixins import PolicyMixin
from core.services import BaseService


class UnitService(PolicyMixin[ClubPolicy, Club], BaseService[Club, ClubRepository]):
    repository_class = ClubRepository
    policy_class = ClubPolicy

    def __init__(self, actor: Optional[User] = None, repository: Optional[ClubRepository] = None) -> None:
        super().__init__(actor, repository)

    def _get_object(self, pk) -> Club:
        return self.repository.get(pk=pk)

    # ------------------------------------------------------------------
    # Lookups and checks
    # ------------------------------------------------------------------

    def club(self, club_pk) -> Club:
        club = Club.objects.filter(pk=club_pk, deleted_at__isnull=True).first()
        if club is None:
            raise NotFound("Club not found.")
        if not is_enabled(club, Module.UNITS):
            label = preferences_of(club).unit_label
            raise NotFound(f"{label} are turned off for this club. Turn on Units in Settings > Modules.")
        return club

    def unit(self, club: Club, unit_pk, *, include_archived: bool = False) -> ClubUnit:
        qs = ClubUnit.objects.filter(club=club, pk=unit_pk).select_related("parent", "club")
        if not include_archived:
            qs = qs.filter(archived_at__isnull=True)
        unit = qs.first()
        if unit is None:
            raise NotFound("Unit not found.")
        return unit

    def actor_membership(self, club: Club) -> Membership:
        membership = (Membership.objects.filter(club=club, user=self.require_actor(), left_at__isnull=True)
                      .select_related("club", "user").first())
        if membership is None:
            raise PermissionDenied("You are not a member of this club.")
        return membership

    def _members_by_user_ids(self, club: Club, user_ids: Iterable) -> list[Membership]:
        ids = {str(i) for i in user_ids}
        members = list(Membership.objects.filter(club=club, user__id__in=ids, left_at__isnull=True)
                       .select_related("club", "user"))
        if len(members) != len(ids):
            raise ValidationError("Some selected users aren't members of this club.")
        return members

    def _can(self, actor: Membership, codename) -> bool:
        return actor.is_owner or actor.has_permission(codename)

    def _require_manage_units(self, club: Club) -> Membership:
        self.authorize(self.policy_for(club).require(P.UNITS_MANAGE, "You need \"Manage units\" to change units."))
        return self.actor_membership(club)

    def _require_assign_in(self, actor: Membership, unit: ClubUnit) -> None:
        """units.assign club-wide, or members.manage inside the unit."""
        if self._can(actor, P.UNITS_ASSIGN) or unit_rules.has_permission_in(actor, unit, P.MEMBERS_MANAGE):
            return
        raise PermissionDenied(f'You can\'t change who is in "{unit.name}".')

    def _require_below(self, actor: Membership, target: Membership, unit: ClubUnit, what: str) -> None:
        if target.pk == actor.pk:
            return
        if not unit_rules.outranks_in(actor, target, unit):
            raise PermissionDenied(
                f"You can't {what} {target.user.username}: they rank the same as or higher than you here.")

    # ------------------------------------------------------------------
    # Reads
    # ------------------------------------------------------------------

    def list_units(self, club_pk, *, include_archived: bool = False):
        """Every unit (flat, parents before children) with lead, member count
        and the viewer's extra permissions in each."""
        club = self.club(club_pk)
        self.authorize(self.policy_for(club).can_access_member_area())
        qs = ClubUnit.objects.filter(club=club)
        if not include_archived:
            qs = qs.filter(archived_at__isnull=True)
        units = list(qs.annotate(member_count=Count(
            "member_links", filter=Q(member_links__membership__left_at__isnull=True), distinct=True))
            .select_related("parent"))
        viewer = Membership.objects.filter(club=club, user=self.actor, left_at__isnull=True).select_related("club").first()
        return {
            "club": club,
            "units": _tree_order(units),
            "leads": unit_rules.leads_of(units),
            "viewer_permissions": unit_rules.permissions_by_unit(viewer, units),
            "unit_label": preferences_of(club).unit_label,
        }

    def unit_members(self, club_pk, unit_pk) -> tuple[ClubUnit, list[dict]]:
        """Members of one unit with the unit roles they hold there."""
        club = self.club(club_pk)
        self.authorize(self.policy_for(club).can_access_member_area())
        unit = self.unit(club, unit_pk)
        links = list(UnitMembership.objects
                     .filter(unit=unit, membership__left_at__isnull=True)
                     .select_related("membership__user", "membership__club")
                     .order_by("joined_at"))
        roles: dict[int, list[Role]] = {}
        for a in (RoleAssignment.objects.filter(unit=unit, membership__in=[l.membership for l in links])
                  .select_related("role").prefetch_related("role__permissions")):
            roles.setdefault(a.membership_id, []).append(a.role)
        lead = unit_rules.leads_of([unit]).get(unit.pk)
        rows = [{
            "membership": link.membership,
            "joined_at": link.joined_at,
            "roles": roles.get(link.membership_id, []),
            "is_lead": bool(lead and lead.pk == link.membership_id),
        } for link in links]
        return unit, rows

    # ------------------------------------------------------------------
    # Units
    # ------------------------------------------------------------------

    def _check_parent(self, club: Club, unit: ClubUnit | None, parent_pk) -> ClubUnit | None:
        if parent_pk in (None, ""):
            return None
        parent = self.unit(club, parent_pk)
        if unit is not None:
            if parent.pk == unit.pk or parent.pk in unit_rules.descendant_ids(unit):
                raise ValidationError({"parent": "A unit can't sit under itself or one of its own units."})
            height = unit_rules.subtree_height(unit)
        else:
            height = 1
        if unit_rules.depth(parent) + height > unit_rules.UNIT_MAX_DEPTH:
            raise ValidationError({"parent": f"Units can nest at most {unit_rules.UNIT_MAX_DEPTH} levels deep."})
        return parent

    def _check_name(self, club: Club, name: str, exclude_pk=None) -> str:
        name = (name or "").strip()
        if not name:
            raise ValidationError({"name": "Give the unit a name."})
        clash = ClubUnit.objects.filter(club=club, name__iexact=name)
        if exclude_pk:
            clash = clash.exclude(pk=exclude_pk)
        if clash.exists():
            raise ValidationError({"name": f'There is already a unit called "{name}".'})
        return name

    @transaction.atomic
    def create_unit(self, club_pk, data: dict) -> ClubUnit:
        club = self.club(club_pk)
        self._require_manage_units(club)
        return ClubUnit.objects.create(
            club=club,
            name=self._check_name(club, data.get("name", "")),
            description=data.get("description", "") or "",
            color=data.get("color", "") or "",
            parent=self._check_parent(club, None, data.get("parent")),
        )

    @transaction.atomic
    def update_unit(self, club_pk, unit_pk, data: dict) -> ClubUnit:
        club = self.club(club_pk)
        self._require_manage_units(club)
        unit = self.unit(club, unit_pk)
        fields: list[str] = []
        if "name" in data:
            unit.name = self._check_name(club, data["name"], exclude_pk=unit.pk)
            fields.append("name")
        for field in ("description", "color"):
            if field in data:
                setattr(unit, field, data[field] or "")
                fields.append(field)
        if "parent" in data:
            unit.parent = self._check_parent(club, unit, data["parent"])
            fields.append("parent")
        if fields:
            unit.save(update_fields=[*fields, "updated_at"])
        return unit

    @transaction.atomic
    def archive_unit(self, club_pk, unit_pk) -> int:
        """Archive a unit and every unit under it. Members, roles and history
        stay; archived units are hidden and grant nothing."""
        club = self.club(club_pk)
        self._require_manage_units(club)
        unit = self.unit(club, unit_pk)
        ids = {unit.pk} | unit_rules.descendant_ids(unit)
        return ClubUnit.objects.filter(pk__in=ids, archived_at__isnull=True).update(archived_at=timezone.now())

    # ------------------------------------------------------------------
    # Members
    # ------------------------------------------------------------------

    @transaction.atomic
    def add_members(self, club_pk, unit_pk, user_ids: list) -> dict[str, list[str]]:
        club = self.club(club_pk)
        actor = self.actor_membership(club)
        unit = self.unit(club, unit_pk)
        self._require_assign_in(actor, unit)
        added, already = [], []
        for member in self._members_by_user_ids(club, user_ids):
            _, created = UnitMembership.objects.get_or_create(membership=member, unit=unit)
            (added if created else already).append(str(member.user_id))
        return {"added": added, "already_in": already}

    @transaction.atomic
    def remove_member(self, club_pk, unit_pk, user_id) -> None:
        """Take someone out of a unit; their unit roles there go with them."""
        club = self.club(club_pk)
        actor = self.actor_membership(club)
        unit = self.unit(club, unit_pk)
        self._require_assign_in(actor, unit)
        member = self._members_by_user_ids(club, [user_id])[0]
        self._require_below(actor, member, unit, "remove")
        deleted, _ = UnitMembership.objects.filter(membership=member, unit=unit).delete()
        if not deleted:
            raise NotFound(f'{member.user.username} isn\'t in "{unit.name}".')
        RoleAssignment.objects.filter(membership=member, unit=unit).delete()

    @transaction.atomic
    def set_lead(self, club_pk, unit_pk, user_id) -> Membership | None:
        """Make someone the unit's lead (they must be in the unit), or clear
        the lead with user_id=None."""
        club = self.club(club_pk)
        actor = self.actor_membership(club)
        if not (self._can(actor, P.UNITS_MANAGE) or self._can(actor, P.UNITS_ASSIGN)):
            raise PermissionDenied("You need \"Manage units\" or \"Assign units\" to choose a lead.")
        unit = self.unit(club, unit_pk)
        lead_role = unit_rules.lead_role_for(club)
        current = RoleAssignment.objects.filter(unit=unit, role__permissions__codename=P.UNIT_LEAD)

        if user_id in (None, ""):
            current.delete()
            return None

        member = self._members_by_user_ids(club, [user_id])[0]
        if not UnitMembership.objects.filter(membership=member, unit=unit).exists():
            raise ValidationError(f'{member.user.username} needs to be in "{unit.name}" before they can lead it.')
        current.exclude(membership=member).delete()
        RoleAssignment.objects.get_or_create(
            membership=member, role=lead_role, unit=unit, defaults={"assigned_by": actor.user})
        return member

    # ------------------------------------------------------------------
    # Unit roles
    # ------------------------------------------------------------------

    def _require_role_in(self, actor: Membership, role: Role, unit: ClubUnit) -> None:
        if role.club_id != unit.club_id:
            raise NotFound("Role not found.")
        if role.is_everyone:
            raise ValidationError("@everyone is given to every member automatically.")
        if role.scope == RoleScope.CLUB:
            raise ValidationError(f'"{role.name}" is a club-wide role. Give it from the role\'s Members tab.')
        if not (self._can(actor, P.ROLES_ASSIGN) or self._can(actor, P.UNITS_ASSIGN)
                or unit_rules.has_permission_in(actor, unit, P.ROLES_ASSIGN)):
            raise PermissionDenied(f'You can\'t give roles in "{unit.name}".')
        if not actor.is_owner and not unit_rules.outranks_in(actor, role, unit):
            raise PermissionDenied(f'"{role.name}" ranks the same as or higher than you here.')

    @transaction.atomic
    def assign_role(self, club_pk, role_pk, unit_pk, user_ids: list) -> dict[str, list[str]]:
        club = self.club(club_pk)
        actor = self.actor_membership(club)
        unit = self.unit(club, unit_pk)
        role = Role.objects.filter(pk=role_pk, club=club).first()
        if role is None:
            raise NotFound("Role not found.")
        self._require_role_in(actor, role, unit)
        if role.permissions.filter(codename=P.UNIT_LEAD).exists():
            raise ValidationError(f'"{role.name}" makes someone the lead. Choose the lead with the lead picker.')
        assigned, already = [], []
        for member in self._members_by_user_ids(club, user_ids):
            if not UnitMembership.objects.filter(membership=member, unit=unit).exists():
                raise ValidationError(f'{member.user.username} isn\'t in "{unit.name}". Add them to it first.')
            self._require_below(actor, member, unit, "change roles of")
            _, created = RoleAssignment.objects.get_or_create(
                membership=member, role=role, unit=unit, defaults={"assigned_by": actor.user})
            (assigned if created else already).append(str(member.user_id))
        return {"assigned": assigned, "already_had": already}

    @transaction.atomic
    def unassign_role(self, club_pk, role_pk, unit_pk, user_ids: list) -> dict[str, list[str]]:
        club = self.club(club_pk)
        actor = self.actor_membership(club)
        unit = self.unit(club, unit_pk, include_archived=True)
        role = Role.objects.filter(pk=role_pk, club=club).first()
        if role is None:
            raise NotFound("Role not found.")
        self._require_role_in(actor, role, unit)
        removed, missing = [], []
        for member in self._members_by_user_ids(club, user_ids):
            self._require_below(actor, member, unit, "change roles of")
            deleted, _ = RoleAssignment.objects.filter(membership=member, role=role, unit=unit).delete()
            (removed if deleted else missing).append(str(member.user_id))
        return {"removed": removed, "did_not_have": missing}


def _tree_order(units: list[ClubUnit]) -> list[ClubUnit]:
    """Parents before children, siblings by name; each unit gets `depth`."""
    children: dict[int | None, list[ClubUnit]] = {}
    ids = {u.pk for u in units}
    for unit in units:
        parent = unit.parent_id if unit.parent_id in ids else None
        children.setdefault(parent, []).append(unit)
    ordered: list[ClubUnit] = []

    def walk(parent, level):
        for unit in sorted(children.get(parent, []), key=lambda u: u.name.lower()):
            unit.depth = level
            ordered.append(unit)
            walk(unit.pk, level + 1)

    walk(None, 1)
    return ordered
