from django.db.models import QuerySet

from apps.accounts.models import User
from apps.clubs.models import Club, LeaveApplication, Membership
from apps.clubs.models.enums import LeaveApplicationStatus
from core.repositories import BaseRepository


class LeaveApplicationRepository(BaseRepository[LeaveApplication]):
    model = LeaveApplication

    def get_queryset(self) -> QuerySet[LeaveApplication]:
        return (
            super()
            .get_queryset()
            .select_related("club", "applicant", "reviewed_by", "membership", "membership__primary_role")
            .prefetch_related("membership__roles")
        )

    def for_club(self, club: Club, *, status: str | None = None) -> QuerySet[LeaveApplication]:
        qs = self.get_queryset().filter(club=club)
        if status:
            qs = qs.filter(status=status)
        return qs

    def for_applicant(self, club: Club, user: User) -> QuerySet[LeaveApplication]:
        return self.get_queryset().filter(club=club, applicant=user)

    def find(self, club: Club, pk) -> LeaveApplication | None:
        return self.get_queryset().filter(club=club, pk=pk).first()

    def pending_for(self, membership: Membership) -> LeaveApplication | None:
        return self.get_queryset().filter(
            membership=membership, status=LeaveApplicationStatus.PENDING
        ).first()
