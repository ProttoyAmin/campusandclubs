import logging
from typing import Any, Iterable, Optional

from django.db import transaction
from django.db.models import QuerySet
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.accounts.models import User
from apps.clubs.models import Club, ClubPermission, Membership, Role
from apps.clubs.repositories import MembershipRepository
from apps.clubs.repositories.invite.invite_usage_repo import InviteUsageRepository
from apps.clubs.repositories.role.role_repo import RoleRepository
from apps.clubs.policies.club import ClubPolicy
from core.mixins import PolicyMixin
from core.services import BaseService

logger = logging.getLogger(__name__)


class RoleService(PolicyMixin[ClubPolicy, Club], BaseService[Role, RoleRepository]):
    """
    Role management. Enforces the role hierarchy:

    * you need `roles.manage` to create or edit roles, and `roles.assign`
      (implied by `roles.manage`) to give roles to members;
    * you can only edit or assign roles that rank strictly below your own
      highest role (the owner outranks everyone; @everyone ranks lowest);
    * you can only grant permissions you have yourself;
    * a role you create or edit must still end up below you.

    The base "may this person do X in this club" checks come from ClubPolicy;
    the hierarchy checks (rank, grantable permissions) live here.
    """
    repository_class = RoleRepository
    policy_class = ClubPolicy

    def __init__(
        self,
        actor: Optional[User] = None,
        repository: Optional[RoleRepository] = None,
    ) -> None:
        super().__init__(actor, repository)
        self.membership_repo = MembershipRepository()
        self.usage_repo = InviteUsageRepository()

    # ------------------------------------------------------------------
    # Reads
    # ------------------------------------------------------------------

    def _get_object(self, pk: str) -> Role:
        return self.repository.get(pk=pk)

    def get_role(self, role_id: str) -> Role:
        return self.repository.get(id=role_id)

    def get_role_with_members(self, role_id: str, club_pk: str) -> Role:
        return self.repository.filter(club__id=club_pk).get(id=role_id)

    def get_role_members(self, club_pk: str, role_id: str) -> QuerySet[Membership]:
        club = get_object_or_404(Club, pk=club_pk)
        role = get_object_or_404(Role, pk=role_id, club=club)
        memberships = self.membership_repo.filter(
            club=club, left_at__isnull=True)
        if not role.is_everyone:
            memberships = memberships.filter(roles=role)
        return memberships.select_related('user').order_by('joined_at')

    def list_roles(self, club_pk: str) -> QuerySet[Role]:
        """Highest rank first, @everyone last. No policy check (internal use)."""
        return self.repository.list_roles(club_pk=club_pk)

    def roles_for_club(self, club: Club, *, user_id: str | None = None) -> QuerySet[Role]:
        """Roles of a club for anyone who can view it; with `user_id`, only
        that member's roles plus @everyone."""
        from django.db.models import Q
        self.authorize(self.policy_for(club).can_view())
        roles = self.list_roles(club_pk=str(club.pk))
        if user_id:
            roles = roles.filter(
                Q(memberships__user_id=user_id,
                  memberships__left_at__isnull=True) | Q(is_everyone=True)
            ).distinct()
        return roles

    def role_detail(self, club: Club, role_id: str) -> Role:
        """One role, for people who can edit roles."""
        from rest_framework.exceptions import NotFound
        self.authorize(self.policy_for(club).can_edit_roles())
        role = self.repository.filter(club=club, id=role_id).first()
        if role is None:
            raise NotFound("Role not found.")
        return role

    def role_members(self, club: Club, role_id: str) -> QuerySet[Membership]:
        """Members holding a role, for people who can edit roles."""
        self.authorize(self.policy_for(club).can_edit_roles())
        return self.get_role_members(club_pk=str(club.pk), role_id=role_id)

    # ------------------------------------------------------------------
    # Hierarchy checks
    # ------------------------------------------------------------------

    def actor_membership(self, club: Club) -> Membership:
        membership = (
            self.membership_repo.filter(
                club=club, user=self.actor, left_at__isnull=True)
            .select_related('club')
            .first()
        )
        if membership is None:
            raise PermissionDenied("You are not a member of this club.")
        return membership

    def ensure_can_manage_roles(self, actor: Membership) -> None:
        self.authorize(self.policy_for(actor.club).can_edit_roles())

    def ensure_can_assign_roles(self, actor: Membership) -> None:
        self.authorize(self.policy_for(actor.club).can_assign_roles())

    def ensure_can_manage_role(self, actor: Membership, role: Role, *, assigning: bool = False) -> None:
        """Actor may edit (or, with assigning=True, give out) this role."""
        if assigning:
            self.ensure_can_assign_roles(actor)
        else:
            self.ensure_can_manage_roles(actor)
        if role.is_everyone or actor.is_owner:
            return
        if not actor.outranks(role):
            raise PermissionDenied(
                f'"{role.name}" ranks the same as or higher than your highest role.'
            )

    @staticmethod
    def grantable_codenames(actor: Membership) -> frozenset[str]:
        """What the actor may put on a role: everything their club-wide roles
        grant or imply (unit-only ones such as unit.lead included, so an
        Administrator can edit a Lead role), limited to modules that are on."""
        from apps.clubs.modules import enabled_modules
        from apps.clubs.permission_registry import REGISTRY, expand, is_available
        modules = enabled_modules(actor.club)
        if actor.is_owner:
            return frozenset(c for c in REGISTRY if is_available(c, modules))
        granted = expand(actor.permission_queryset().values_list("codename", flat=True))
        return frozenset(c for c in granted if is_available(c, modules))

    @staticmethod
    def ensure_fits_scope(scope: str, permissions: Iterable[ClubPermission]) -> None:
        """A club-wide role can't hold unit-only permissions, and a unit role
        can't hold club-only ones (kick, ban, settings...)."""
        from apps.clubs.models.role_assignment import RoleScope
        from apps.clubs.permission_registry import REGISTRY, Scope
        if scope == RoleScope.ANY:
            return
        needed = Scope.UNIT if scope == RoleScope.UNIT else Scope.CLUB
        wrong = sorted(
            p.codename for p in permissions
            if p.codename in REGISTRY and needed not in REGISTRY[p.codename].scopes
        )
        if wrong:
            where = "inside a unit" if needed is Scope.UNIT else "club-wide"
            raise ValidationError(
                f"These permissions can't be given {where}: {', '.join(wrong)}.")

    def ensure_can_grant(self, actor: Membership, permissions: Iterable[ClubPermission]) -> None:
        """Actor may only hand out permissions they have."""
        missing = sorted(
            {p.codename for p in permissions} -
            set(self.grantable_codenames(actor))
        )
        if missing:
            raise PermissionDenied(
                f"You can't grant permissions you don't have: {', '.join(missing)}."
            )

    def ensure_below_actor(self, actor: Membership, role: Role) -> None:
        """After a create/edit, the role must still rank below the actor."""
        if role.is_everyone or actor.is_owner:
            return
        if not actor.outranks(role):
            raise PermissionDenied(
                "That would make the role rank the same as or higher than your highest role."
            )

    # ------------------------------------------------------------------
    # Writes
    # ------------------------------------------------------------------

    @transaction.atomic
    def create_role(self, club: Club, data: dict[str, Any]) -> Role:
        actor = self.actor_membership(club)
        self.ensure_can_manage_roles(actor)

        from apps.clubs.models.role_assignment import RoleScope
        from apps.clubs.modules import is_enabled
        from apps.clubs.permission_registry import Module

        scope = data.get('scope') or RoleScope.CLUB
        if scope not in RoleScope.values:
            raise ValidationError({'scope': f'Pick one of: {", ".join(RoleScope.values)}.'})
        if scope != RoleScope.CLUB and not is_enabled(club, Module.UNITS):
            raise ValidationError({'scope': 'Unit roles need the Units module. Turn it on in Settings > Modules.'})
        if scope == RoleScope.UNIT and data.get('is_default'):
            raise ValidationError({'is_default': 'A unit role can\'t be given to everyone who joins.'})

        permissions = list(data.get('permissions', []))
        self.ensure_can_grant(actor, permissions)
        self.ensure_fits_scope(scope, permissions)

        role = self.repository.create(
            club=club,
            name=data['name'].strip(),
            color=data.get('color'),
            is_default=data.get('is_default', False),
            scope=scope,
        )
        role.permissions.set(permissions)
        self.ensure_below_actor(actor, role)  # raising rolls the create back
        return role

    @transaction.atomic
    def update_role(self, role: Role, data: dict[str, Any]) -> Role:
        actor = self.actor_membership(role.club)
        self.ensure_can_manage_role(actor, role)

        if data.get('is_default') and role.scope == 'unit':
            raise ValidationError({'is_default': 'A unit role can\'t be given to everyone who joins.'})
        for field in ('name', 'color', 'is_default'):
            if field in data:
                setattr(role, field, data[field].strip()
                        if field == 'name' else data[field])
        if role.is_everyone:
            role.name = Role.EVERYONE_ROLE_NAME
            role.is_default = False
        role.save()

        if 'permissions' in data:
            new_permissions = list(data['permissions'])
            current = set(role.permissions.values_list('pk', flat=True))
            changed = [p for p in new_permissions if p.pk not in current]
            removed = current - {p.pk for p in new_permissions}
            # Granting needs the permission; removing one you lack is also blocked
            self.ensure_can_grant(
                actor, changed + list(ClubPermission.objects.filter(pk__in=removed)))
            self.ensure_fits_scope(role.scope, changed)
            role.permissions.set(new_permissions)

        self.ensure_below_actor(actor, role)
        return role

    @transaction.atomic
    def assign_role(self, club_pk: str, role_id: str, member_ids: list) -> dict[str, list[str]]:
        """Give a role to members, identified by their user ids."""
        club = get_object_or_404(Club, pk=club_pk, deleted_at__isnull=True)
        role = get_object_or_404(Role, pk=role_id, club=club)

        if role.is_everyone:
            raise ValidationError(
                "@everyone is given to every member automatically.")
        from apps.clubs.models.role_assignment import RoleScope
        if role.scope == RoleScope.UNIT:
            raise ValidationError(
                f'"{role.name}" is a unit role. It can only be given inside a unit.')

        actor = self.actor_membership(club)
        self.ensure_can_manage_role(actor, role, assigning=True)

        unique_ids = {str(i) for i in member_ids}
        members = list(
            self.membership_repo.filter(
                club=club, user__id__in=unique_ids, left_at__isnull=True
            ).select_related('club', 'user')
        )
        if len(members) != len(unique_ids):
            raise ValidationError(
                "Some selected users aren't members of this club.")

        assigned: list[str] = []
        already_had: list[str] = []
        for member in members:
            if member.pk != actor.pk and not actor.is_owner and not actor.outranks(member):
                raise PermissionDenied(
                    f"You can't change roles of {member.user.username}: they rank the same as or higher than you."
                )
            if member.roles.filter(pk=role.pk).exists():
                already_had.append(str(member.user.id))
                continue
            self.membership_repo.add_role(member, role)
            assigned.append(str(member.user.id))

        return {'assigned': assigned, 'already_had': already_had}

    @transaction.atomic
    def unassign_role(self, club_pk: str, role_id: str, member_ids: list) -> dict[str, list[str]]:
        """Take a role away from members (user ids). Same rules as giving it:
        roles.assign, the role below your highest one, and each member below
        you (you may drop your own roles)."""
        club = get_object_or_404(Club, pk=club_pk, deleted_at__isnull=True)
        role = get_object_or_404(Role, pk=role_id, club=club)

        if role.is_everyone:
            raise ValidationError("@everyone can't be taken away from members.")

        actor = self.actor_membership(club)
        self.ensure_can_manage_role(actor, role, assigning=True)

        unique_ids = {str(i) for i in member_ids}
        members = list(
            self.membership_repo.filter(
                club=club, user__id__in=unique_ids, left_at__isnull=True
            ).select_related('club', 'user')
        )
        if len(members) != len(unique_ids):
            raise ValidationError("Some selected users aren't members of this club.")

        removed: list[str] = []
        did_not_have: list[str] = []
        for member in members:
            if member.pk != actor.pk and not actor.is_owner and not actor.outranks(member):
                raise PermissionDenied(
                    f"You can't change roles of {member.user.username}: they rank the same as or higher than you."
                )
            if not member.roles.filter(pk=role.pk).exists():
                did_not_have.append(str(member.user.id))
                continue
            member.roles.remove(role)  # the club-wide RoleAssignment follows (signals.py)
            removed.append(str(member.user.id))

        return {'removed': removed, 'did_not_have': did_not_have}

    def delete_role(self, club_pk: str, role_id: str):
        club = get_object_or_404(Club, pk=club_pk, deleted_at__isnull=True)
        role = get_object_or_404(Role, pk=role_id, club=club)

        actor = self.actor_membership(club)
        self.ensure_can_manage_role(actor, role)

        self.ensure_below_actor(actor, role)
        self.repository.delete(role)
