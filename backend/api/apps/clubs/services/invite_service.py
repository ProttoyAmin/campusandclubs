from apps.clubs.models.enums import JoinMethod
from core.constants import DEFAULT_MEMBER_COLOR
from core.constants import DEFAULT_MEMBER_ROLE
from apps.clubs.models import Role
from rest_framework.request import Request
from django.utils import timezone
from apps.clubs.dtos.invite_dto import InviteUsageDTO
from apps.clubs.repositories.invite.invite_usage_repo import InviteUsageRepository
from apps.clubs.repositories import MembershipRepository
from typing import Iterable, Optional
from apps.clubs.models.utils import default_invite_expires_at
from apps.clubs.models.enums import InviteStatus
from apps.clubs.models.enums import InviteType
from apps.clubs.policies.club import ClubPolicy
from core.mixins import PolicyMixin
from django.db.models import QuerySet
from apps.clubs.models import Club, Membership
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import ValidationError, NotFound, PermissionDenied
from apps.clubs.dtos.invite_dto import InviteDTO
from apps.clubs.dtos.invite_dto import InviteAttrs
from apps.accounts.models import User
from apps.clubs.models import Invite
from core.services import BaseService
from apps.clubs.repositories.invite.invite_repo import InviteRepository
import logging

logger = logging.getLogger(__name__)

#: The default invite anyone with invites.create can make.
DEFAULT_INVITE_DAYS = 30


class InviteService(BaseService[Invite, InviteRepository], PolicyMixin[ClubPolicy, Club]):
    """Club invites. invites.create may create; invites.manage lists, pauses and removes."""
    repository_class = InviteRepository
    policy_class = ClubPolicy

    def __init__(
        self,
        actor: Optional[User] = None,
        repository: Optional[InviteRepository] = None,
    ) -> None:
        super().__init__(actor, repository)
        self.membership_repo = MembershipRepository()
        self.usage_repo = InviteUsageRepository()

    def list_club_invites(self, club: Club) -> QuerySet[Invite]:
        self.authorize(self.policy_for(club).can_manage_invites())
        return Invite.objects.filter(
            invite_type=InviteType.CLUB, club=club
        ).select_related('created_by', 'event', 'club')

    def _creators(self, club: Club, invites: Iterable[Invite]) -> dict:
        """created_by id -> their active membership in the club (one query)."""
        user_ids = {i.created_by_id for i in invites if i.created_by_id}
        if not user_ids:
            return {}
        return {m.user_id: m for m in Membership.objects.filter(
            club=club, user_id__in=user_ids, left_at__isnull=True)}

    def manageable_invite_ids(self, club: Club, invites: Iterable[Invite]) -> set:
        """Ids of the invites the actor may pause or remove (see
        ClubPolicy.can_manage_invite), for the list's `can_manage` flag."""
        invites = list(invites)
        creators = self._creators(club, invites)
        policy = self.policy_for(club)
        return {i.pk for i in invites
                if policy.can_manage_invite(i, creators.get(i.created_by_id)).allowed}

    def _authorize_invite_change(self, invite: Invite) -> None:
        creator = self._creators(invite.club, [invite]).get(invite.created_by_id)
        self.authorize(self.policy_for(invite.club).can_manage_invite(invite, creator))

    def invite_action(self, invite: Invite) -> str:
        """What the invite page should offer the viewer: login, already_joined or accept."""
        if not getattr(self.actor, "is_authenticated", False):
            return "login"
        if self.policy_for(invite.club).is_member:
            return "already_joined"
        return "accept"

    def create(self, attrs: InviteAttrs) -> Invite:
        actor = self.require_actor()
        club = get_object_or_404(
            Club, id=attrs['club_id'], deleted_at__isnull=True)

        if attrs.get('invite_type') != InviteType.CLUB and not attrs.get('event_id'):
            raise ValidationError(
                {'detail': 'Event ID is required for event invites'})

        from apps.clubs.models import Event

        event = Event.objects.filter(pk=attrs.get("event_id")).first()

        if attrs.get('invite_type') != InviteType.CLUB and event is None:
            raise NotFound("Event not found.")

        self.authorize(self.policy_for(club).can_create_invite())

        if event is not None and event.club_id != club.pk:
            raise NotFound("Event not found.")

        # Anything beyond the default invite (30 days, no limit, no role,
        # no message) needs roles.assign (admins have it).
        expires_in = attrs.get("expires_in") or DEFAULT_INVITE_DAYS
        customized = (
            expires_in != DEFAULT_INVITE_DAYS
            or attrs.get("max_uses")
            or attrs.get("role_id")
            or (attrs.get("message") or "").strip()
        )
        if customized:
            self.authorize(self.policy_for(club).can_customize_invites())

        role = self._invite_role(club, attrs.get("role_id"))

        data = InviteDTO(
            invite_type=attrs.get('invite_type'),
            club=club,
            event=event if attrs.get(
                'invite_type') != InviteType.CLUB else None,
            message=attrs.get('message'),
            created_by=actor,
            status=InviteStatus.ONGOING,
            expires_at=attrs.get(
                "expires_at") or default_invite_expires_at(expires_in),
            code=Invite.generate_code(),
            role=role,
            max_uses=attrs.get("max_uses"),
            max_age=expires_in * 24 * 60 * 60,
        )
        try:
            invite = self.repository.create(data)
        except Exception as e:
            logger.error(
                f'Invite creation failed by {self.actor} for club {club} with error {e}')
            raise ValidationError({'detail': f'Invite created failed {e}'})

        logger.info(
            f'Invite created successfully by {self.actor} for club {club} with code {invite.code}')

        return self.repository.get(pk=invite.pk)

    def _invite_role(self, club: Club, role_id) -> Role | None:
        """An invite may carry a role: one of this club's roles (not
        @everyone). The inviter needs roles.assign and must outrank it."""
        if not role_id:
            return None
        role = Role.objects.filter(pk=role_id, club=club).first()
        if role is None:
            raise ValidationError(
                {"role_id": "That role doesn't exist in this club."})
        if role.is_everyone:
            raise ValidationError(
                {"role_id": "Everyone gets @everyone already; pick another role."})

        policy = self.policy_for(club)
        self.authorize(policy.can_assign_roles(),
                       "You need the \"Assign roles\" permission to attach a role to an invite.")
        if not policy.is_owner and not policy.membership.outranks(role):
            raise PermissionDenied(
                f'"{role.name}" ranks the same as or higher than your highest role.')
        return role

    def accept_invite(self, code: str, request: Optional[Request] = None) -> Invite:
        """Accept as the actor. `request` defaults to the one the service was built with."""
        actor = self.require_actor()
        request = request if request is not None else self.request
        meta = getattr(request, "META", {}) or {}
        invite = self.repository.get(code=code)

        if not invite:
            raise ValidationError({'detail': 'Invite not found'})

        if invite.is_expired:
            raise ValidationError({'detail': 'This invite has expired'})

        if invite.status != InviteStatus.ONGOING:
            raise ValidationError(
                {'detail': f'This invite is {invite.status} and can\'t be used right now'})

        if invite.max_uses and invite.uses >= invite.max_uses:
            raise ValidationError(
                {'detail': 'This invite has reached its maximum uses'})

        if invite.invite_type == InviteType.CLUB:
            # An invite skips the club's access rule, never its scope:
            # exclusive needs the club's institute, intra any affiliation.
            decision = self.policy_for(invite.club).can_accept_invite()
            if not decision.allowed:
                # Already a member stays a 400 (as before); scope is a 403.
                if self.policy_for(invite.club).is_member:
                    raise ValidationError({'detail': decision.reason})
                self.authorize(decision)

        if self.usage_repo.exists(invite=invite, user=actor):
            raise ValidationError({'detail': 'Invite already used'})

        dto = InviteUsageDTO(
            invite=invite,
            user=actor,
            ip_address=meta.get('REMOTE_ADDR') or '',
            user_agent=meta.get('HTTP_USER_AGENT') or '',
            used_at=timezone.now()
        )

        self.usage_repo.create(dto)
        self.repository.update_uses(code)

        if invite.invite_type == InviteType.CLUB:
            # Same path as every other join: creates or reactivates the
            # membership and makes sure the club has its @everyone role.
            from apps.clubs.services.club.club_service import ClubService
            membership = ClubService(actor=self.actor).admit(
                invite.club, actor, join_method=JoinMethod.INVITE)
            # The invite's role (checked against the inviter when the invite
            # was created). A role deleted since then is simply skipped.
            role = invite.role
            if role is not None and role.club_id == invite.club_id and not role.is_everyone:
                self.membership_repo.add_role(membership, role)

        return self.repository.accept(code)

    def get_by_code(self, code: str) -> Invite:
        invite = self.repository.get_or_none(code=code)
        if not invite:
            raise ValidationError({'detail': 'Invite not found'})

        # if invite.is_expired:
        #     raise ValidationError({'detail': 'This invitation is expired'})

        # if invite.status == InviteStatus.PAUSED:
        #     raise ValidationError({'detail': 'This invitation is paused'})

        return invite

    def update_invite_status(self, code: str, status: InviteStatus) -> Invite:
        invite = self.get_by_code(code)

        # invites.manage, and the creator must rank below you
        self._authorize_invite_change(invite)

        if invite.status == InviteStatus.EXPIRED or invite.is_expired:
            raise ValidationError(f'This invitation is expired')

        if invite.status == status:
            raise ValidationError(f'This invitation is already {status}')

        return self.repository.update_status(invite.code, status)

    def remove_invite(self, code: str) -> None:
        invite = self.get_by_code(code)

        self._authorize_invite_change(invite)

        return self.repository.delete(invite)
