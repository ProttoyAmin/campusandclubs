# clubs/strategies/scopes/base.py

from abc import ABC, abstractmethod

from django.db.models import QuerySet

from apps.accounts.models import User
from apps.clubs.models import Club
from apps.clubs.dtos.decisions import Decision


def claimed_affiliations(actor: User) -> QuerySet:
    """
    The affiliations a user has claimed and that count for club scopes:
    not pending, not rejected and not removed.

    Today that means email-confirmed ones. When another verification method
    or a new status is added, change this one function.
    """
    from apps.institutes.models.choices import AffiliationStatus

    if not getattr(actor, "is_authenticated", False):
        from apps.institutes.models import InstituteAffiliate
        return InstituteAffiliate.objects.none()

    return actor.affiliations.exclude(
        status__in=[AffiliationStatus.PENDING, AffiliationStatus.REJECTED]
    ).filter(removed_at__isnull=True)


class MembershipScopeStrategy(ABC):
    """Strategy: who may become a member of a club, given its scope."""

    @abstractmethod
    def evaluate(
        self,
        actor: User,
        club: Club,
    ) -> Decision:
        ...
