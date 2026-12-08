# clubs/strategies/scopes/exclusive.py
from .base import MembershipScopeStrategy, claimed_affiliations
from apps.clubs.dtos.decisions import Decision
from apps.accounts.models import User
from apps.clubs.models import Club


class ExclusiveScopeStrategy(MembershipScopeStrategy):
    """A claimed affiliation with the club's own institute (its origin)."""

    def evaluate(self, actor: User, club: Club) -> Decision:
        if club.origin is None:
            # An exclusive club needs an origin; without one nobody qualifies.
            return Decision(False, "This club is exclusive but has no institute set.")

        if claimed_affiliations(actor).filter(institute_id=club.origin.id).exists():
            return Decision(True, "")

        return Decision(
            False,
            f"This club is exclusive to {club.origin.name}. "
            "Add and confirm your affiliation with it to join."
        )
