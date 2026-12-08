# clubs/strategies/scopes/intra.py
from .base import MembershipScopeStrategy, claimed_affiliations
from apps.clubs.dtos.decisions import Decision
from apps.accounts.models import User
from apps.clubs.models import Club


class IntraScopeStrategy(MembershipScopeStrategy):
    """At least one claimed affiliation, with any institute."""

    def evaluate(self, actor: User, club: Club) -> Decision:
        if claimed_affiliations(actor).exists():
            return Decision(True, "")

        return Decision(
            False,
            "This club is only for people with an institute affiliation. Add and confirm one first."
        )
