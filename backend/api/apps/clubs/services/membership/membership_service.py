from typing import Optional

from rest_framework.exceptions import NotFound

from apps.accounts.models import User
from apps.clubs.models import Club, Membership
from apps.clubs.repositories import MembershipRepository
from apps.clubs.policies.club import ClubPolicy
from core.mixins import PolicyMixin
from core.services import BaseService


class MembershipService(PolicyMixin[ClubPolicy, Club], BaseService[Membership, MembershipRepository]):
    """Reading club memberships. Members-only reads are checked with ClubPolicy."""
    repository_class = MembershipRepository
    policy_class = ClubPolicy

    def __init__(
        self,
        actor: Optional[User] = None,
        repository: Optional[MembershipRepository] = None,
    ) -> None:
        super().__init__(actor, repository)

    def get_member_detail(self, club: Club, username: str) -> Membership:
        """An active member of `club`, looked up by their username (members only)."""
        self.authorize(self.policy_for(club).can_view_member())
        membership = self.repository.get_member_detail(club_pk=str(club.pk), username=username)
        if membership is None:
            raise NotFound("This member doesn't exist in this club.")
        return membership

    def get_member_by_user_id(self, club: Club, user_id: str) -> Membership:
        """An active member of `club`, looked up by their user id (members only)."""
        self.authorize(self.policy_for(club).can_view_member())
        membership = (
            self.repository.filter(club=club, user_id=user_id, left_at__isnull=True)
            .select_related("user", "club", "primary_role")
            .prefetch_related("roles")
            .first()
        )
        if membership is None:
            raise NotFound("User is not a member of this club.")
        return membership
