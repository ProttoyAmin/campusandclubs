"""
Member moderation: kick, ban and timeout (all stored as MemberSanction rows).

    kick     members.kick  -> removed now (period closed as `kicked`, roles
                              snapshotted and cleared). Nothing is blocked:
                              they may rejoin or apply again, or use an invite.
    ban      members.ban   -> removed if a member, open applications and leave
                              requests closed. Blocks join, apply and invites
                              until `unban`. Works on non-members too.
    timeout  members.kick  -> stays a member; can't post, comment or join
                              events until `expires_at` (or until lifted).

Every action needs the moderator to outrank the target (the owner outranks
everyone and can never be targeted). Each one sends the user an in-app notice.
"""
from datetime import timedelta
from typing import Optional

from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from apps.accounts.models import User
from apps.clubs.models import Club, MemberSanction, Membership, MembershipApplication
from apps.clubs.models.enums import LeaveApplicationStatus, LeaveReason, SanctionType
from apps.clubs.models.membership.form.enums import ApplicationStatus, OPEN_APPLICATION_STATUSES
from apps.clubs.permission_registry import PermissionCodename as P
from apps.clubs.policies.club import ClubPolicy
from apps.clubs.repositories import MembershipRepository
from apps.clubs.repositories.membership.sanction_repo import MemberSanctionRepository
from apps.clubs.services.notifier import ClubNotifier
from apps.clubs.utils.cache import bump_clubs_list_version
from core.mixins import PolicyMixin
from core.services import BaseService

#: Longest timeout, like Discord (28 days).
MAX_TIMEOUT = timedelta(days=28)


class ModerationService(PolicyMixin[ClubPolicy, Club], BaseService[MemberSanction, MemberSanctionRepository]):
    repository_class = MemberSanctionRepository
    policy_class = ClubPolicy

    def __init__(
        self,
        actor: Optional[User] = None,
        repository: Optional[MemberSanctionRepository] = None,
    ) -> None:
        super().__init__(actor, repository)
        self.membership_repository = MembershipRepository()

    # ------------------------------------------------------------------
    # Kick
    # ------------------------------------------------------------------

    def kick(self, club: Club, username: str, *, reason: str = "") -> MemberSanction:
        actor = self.require_actor()
        self.authorize(self.policy_for(club).require(P.MEMBERS_KICK))
        target = self._active_member(club, username)
        self.authorize(self.policy_for(club).can_kick(target))

        with transaction.atomic():
            sanction = self.repository.create(
                club=club, user=target.user, membership=target,
                type=SanctionType.KICK, reason=reason, issued_by=actor)
            self._remove(target, LeaveReason.KICKED)
        bump_clubs_list_version()
        ClubNotifier.sanctioned(sanction)
        return sanction

    # ------------------------------------------------------------------
    # Ban / unban
    # ------------------------------------------------------------------

    def ban(self, club: Club, username: str, *, reason: str = "") -> MemberSanction:
        actor = self.require_actor()
        self.authorize(self.policy_for(club).require(P.MEMBERS_BAN))
        user = self._user(username)
        target = self._membership_or_none(club, user)
        self.authorize(self.policy_for(club).can_ban(user, target))

        if self.repository.active_ban(club, user):
            raise ValidationError({"detail": f"{user.username} is already banned from this club."})

        now = timezone.now()
        with transaction.atomic():
            sanction = self.repository.create(
                club=club, user=user, membership=target,
                type=SanctionType.BAN, reason=reason, issued_by=actor)
            if target is not None:
                self._remove(target, LeaveReason.BANNED)
            # Close anything still open for them in this club.
            MembershipApplication.objects.filter(
                club=club, applicant=user, status__in=OPEN_APPLICATION_STATUSES,
            ).update(status=ApplicationStatus.REJECTED, reviewed_by=actor, reviewed_at=now, rejected_at=now)
            # A ban makes a running timeout pointless.
            for timeout in self.repository.for_club(club, type=SanctionType.TIMEOUT, active=True).filter(user=user):
                self.repository.revoke(timeout, by=actor)
        bump_clubs_list_version()
        ClubNotifier.sanctioned(sanction)
        return sanction

    def unban(self, club: Club, username: str) -> MemberSanction:
        actor = self.require_actor()
        user = self._user(username)
        ban = self.repository.active_ban(club, user)
        if ban is None:
            raise NotFound(f"{user.username} isn't banned from this club.")
        self.authorize(self.policy_for(club).can_revoke_sanction(ban))
        self.repository.revoke(ban, by=actor)
        ClubNotifier.sanction_revoked(ban)
        return ban

    # ------------------------------------------------------------------
    # Timeout
    # ------------------------------------------------------------------

    def timeout(
        self, club: Club, username: str, *, duration: timedelta, reason: str = ""
    ) -> MemberSanction:
        actor = self.require_actor()
        self.authorize(self.policy_for(club).require(P.MEMBERS_KICK))
        target = self._active_member(club, username)
        self.authorize(self.policy_for(club).can_timeout(target))

        if duration <= timedelta(0) or duration > MAX_TIMEOUT:
            raise ValidationError({"duration_minutes": "A timeout lasts from 1 minute up to 28 days."})

        with transaction.atomic():
            # A new timeout replaces a running one (shorter or longer).
            for running in self.repository.for_club(club, type=SanctionType.TIMEOUT, active=True).filter(user=target.user):
                self.repository.revoke(running, by=actor)
            sanction = self.repository.create(
                club=club, user=target.user, membership=target,
                type=SanctionType.TIMEOUT, reason=reason, issued_by=actor,
                expires_at=timezone.now() + duration)
        ClubNotifier.sanctioned(sanction)
        return sanction

    def lift_timeout(self, club: Club, username: str) -> MemberSanction:
        actor = self.require_actor()
        user = self._user(username)
        timeout = self.repository.active_timeout(club, user)
        if timeout is None:
            raise NotFound(f"{user.username} isn't timed out in this club.")
        self.authorize(self.policy_for(club).can_revoke_sanction(timeout))
        self.repository.revoke(timeout, by=actor)
        ClubNotifier.sanction_revoked(timeout)
        return timeout

    # ------------------------------------------------------------------
    # Reading
    # ------------------------------------------------------------------

    def list_for_club(
        self, club: Club, *, type: str | None = None, active: bool | None = None, username: str | None = None,
    ) -> QuerySet[MemberSanction]:
        self.authorize(self.policy_for(club).can_view_sanctions())
        if type and type not in SanctionType.values:
            raise ValidationError({"type": f"Use one of: {', '.join(SanctionType.values)}."})
        return self.repository.for_club(club, type=type, active=active, username=username)

    def my_status(self, club: Club) -> dict:
        """The actor's own ban/timeout in this club (for the club page)."""
        policy = self.policy_for(club)
        return {"ban": policy.active_ban, "timeout": policy.active_timeout}

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _remove(self, membership: Membership, reason: LeaveReason) -> None:
        """Soft-remove: close the period with a snapshot, clear roles and
        departments, set left_at; close a pending leave request."""
        from apps.clubs.repositories.membership.leave_repo import LeaveApplicationRepository
        pending = LeaveApplicationRepository().pending_for(membership)
        if pending:
            pending.status = LeaveApplicationStatus.WITHDRAWN
            pending.withdrawn_at = timezone.now()
            pending.save(update_fields=["status", "withdrawn_at", "updated_at"])
        self.membership_repository.leave(membership, reason=reason)

    @staticmethod
    def _user(username: str) -> User:
        user = User.objects.filter(username=username).first()
        if user is None:
            raise NotFound("User not found.")
        return user

    @staticmethod
    def _membership_or_none(club: Club, user: User) -> Membership | None:
        return (
            Membership.objects.filter(club=club, user=user, left_at__isnull=True)
            .select_related("user").prefetch_related("roles").first()
        )

    def _active_member(self, club: Club, username: str) -> Membership:
        membership = self._membership_or_none(club, self._user(username))
        if membership is None:
            raise NotFound("This user isn't a member of this club.")
        return membership
