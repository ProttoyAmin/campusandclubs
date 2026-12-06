from typing import Optional

from rest_framework.exceptions import NotFound

from apps.accounts.models import User
from apps.clubs.models import Club, Membership
from apps.clubs.repositories import MembershipRepository
from core.services import BaseService


class MembershipService(BaseService[Membership, MembershipRepository]):
    repository_class = MembershipRepository

    def __init__(
        self,
        actor: Optional[User] = None,
        repository: Optional[MembershipRepository] = None,
    ) -> None:
        super().__init__(actor, repository)

    def get_member_detail(self, club: Club, username: str) -> Membership:
        """An active member of `club`, looked up by their username."""
        membership = self.repository.get_member_detail(club_pk=str(club.pk), username=username)
        if membership is None:
            raise NotFound("This member doesn't exist in this club.")
        return membership
