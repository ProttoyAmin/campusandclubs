"""
Leaving a club.

Two ways out, decided by the club's `preferences.leave_application`:

* off -> `leave()` leaves right away; members holding roles are blocked
  until an admin removes them (ClubPolicy.can_leave).
* on  -> `leave()` files a LeaveApplication instead. Members with roles may
  ask; a reviewer with `leaves.review` who outranks them approves it, which
  snapshots and clears their roles and sets `left_at`.

Either way the membership row stays (soft leave) and its MembershipPeriod is
closed with a snapshot, so the member's history survives.
"""
from dataclasses import dataclass
from typing import Optional

from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from apps.accounts.models import User
from apps.clubs.models import Club, LeaveApplication, Membership
from apps.clubs.models.enums import LeaveApplicationStatus, LeaveReason
from apps.clubs.policies.club import ClubPolicy
from apps.clubs.repositories import MembershipRepository
from apps.clubs.repositories.membership.leave_repo import LeaveApplicationRepository
from apps.clubs.utils.cache import bump_clubs_list_version
from core.mixins import PolicyMixin
from core.services import BaseService


@dataclass(frozen=True)
class LeaveResult:
    """What `leave()` did: left now, or filed a request."""
    left: bool
    application: Optional[LeaveApplication] = None


class LeaveService(PolicyMixin[ClubPolicy, Club], BaseService[LeaveApplication, LeaveApplicationRepository]):
    repository_class = LeaveApplicationRepository
    policy_class = ClubPolicy

    def __init__(
        self,
        actor: Optional[User] = None,
        repository: Optional[LeaveApplicationRepository] = None,
    ) -> None:
        super().__init__(actor, repository)
        self.membership_repository = MembershipRepository()

    # ------------------------------------------------------------------
    # Member side
    # ------------------------------------------------------------------

    def leave(self, club: Club, *, reason: str | None = None) -> LeaveResult:
        """DELETE /leave/: leave now, or file a request when the club wants one."""
        if self._requires_application(club):
            return LeaveResult(left=False, application=self.request_leave(club, reason=reason))

        self.require_actor()
        self.authorize(self.policy_for(club).can_leave())
        membership = self._actor_membership(club)
        with transaction.atomic():
            self._withdraw_pending(membership)
            self.membership_repository.leave(membership, reason=LeaveReason.LEFT)
        bump_clubs_list_version()
        return LeaveResult(left=True)

    def request_leave(self, club: Club, *, reason: str | None = None) -> LeaveApplication:
        """File a leave request (works even if the club later turns requests off)."""
        user = self.require_actor()
        self.authorize(self.policy_for(club).can_request_leave())
        membership = self._actor_membership(club)

        if self.repository.pending_for(membership):
            raise ValidationError({"detail": "You already have a pending leave request for this club."})

        return self.repository.create(
            club=club,
            membership=membership,
            applicant=user,
            reason=(reason or "").strip() or None,
        )

    def my_requests(self, club: Club) -> QuerySet[LeaveApplication]:
        return self.repository.for_applicant(club, self.require_actor())

    def withdraw(self, club: Club, pk) -> LeaveApplication:
        application = self._find(club, pk)
        self.authorize(self.policy_for(club).can_withdraw_leave(application))
        application.status = LeaveApplicationStatus.WITHDRAWN
        application.withdrawn_at = timezone.now()
        application.save(update_fields=["status", "withdrawn_at", "updated_at"])
        return application

    # ------------------------------------------------------------------
    # Reviewer side (leaves.review)
    # ------------------------------------------------------------------

    def list_for_club(self, club: Club, *, status: str | None = None) -> QuerySet[LeaveApplication]:
        self.authorize(self.policy_for(club).can_review_leaves())
        return self.repository.for_club(club, status=status)

    def get(self, club: Club, pk) -> LeaveApplication:
        """Reviewers see any request; applicants see their own."""
        application = self._find(club, pk)
        if application.applicant_id != getattr(self.actor, "pk", None):
            self.authorize(self.policy_for(club).can_review_leaves())
        return application

    def approve(self, club: Club, pk) -> LeaveApplication:
        reviewer = self.require_actor()
        application = self._find(club, pk)
        self.authorize(self.policy_for(club).can_review_leave(application))
        self._ensure_pending(application)

        membership = application.membership
        if membership.left_at is not None:
            raise ValidationError({"detail": "This member has already left the club."})

        now = timezone.now()
        with transaction.atomic():
            application.status = LeaveApplicationStatus.APPROVED
            application.reviewed_by = reviewer
            application.reviewed_at = now
            application.save(update_fields=["status", "reviewed_by", "reviewed_at", "updated_at"])
            # Snapshot + clear roles and departments, set left_at.
            self.membership_repository.leave(
                membership, reason=LeaveReason.LEAVE_APPROVED, leave_application=application)
        bump_clubs_list_version()
        return application

    def reject(self, club: Club, pk) -> LeaveApplication:
        reviewer = self.require_actor()
        application = self._find(club, pk)
        self.authorize(self.policy_for(club).can_review_leave(application))
        self._ensure_pending(application)

        application.status = LeaveApplicationStatus.REJECTED
        application.reviewed_by = reviewer
        application.reviewed_at = timezone.now()
        application.save(update_fields=["status", "reviewed_by", "reviewed_at", "updated_at"])
        return application

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _requires_application(self, club: Club) -> bool:
        from apps.clubs.models import ClubPreference
        prefs, _ = ClubPreference.objects.get_or_create(club=club)
        return prefs.leave_application

    def _actor_membership(self, club: Club) -> Membership:
        membership = self.policy_for(club).membership
        if membership is None:
            raise NotFound("You are not a member of this club.")
        return membership

    def _find(self, club: Club, pk) -> LeaveApplication:
        application = self.repository.find(club, pk)
        if application is None:
            raise NotFound("Leave request not found.")
        return application

    @staticmethod
    def _ensure_pending(application: LeaveApplication) -> None:
        if application.status != LeaveApplicationStatus.PENDING:
            raise ValidationError({"detail": f"This leave request is already {application.status}."})

    def _withdraw_pending(self, membership: Membership) -> None:
        """Leaving directly closes any request still pending."""
        pending = self.repository.pending_for(membership)
        if pending:
            pending.status = LeaveApplicationStatus.WITHDRAWN
            pending.withdrawn_at = timezone.now()
            pending.save(update_fields=["status", "withdrawn_at", "updated_at"])
