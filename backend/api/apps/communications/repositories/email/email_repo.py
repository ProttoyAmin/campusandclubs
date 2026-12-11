from django.db.models import Q, QuerySet

from apps.accounts.models import User
from apps.clubs.models import Club
from apps.communications.models import Email
from core.repositories import BaseRepository


class EmailRepository(BaseRepository[Email]):
    model = Email

    def visible_to(self, user: User) -> QuerySet[Email]:
        """Emails the user sent or received."""
        return (self.get_queryset()
                .filter(Q(sender=user) | Q(recipients__user=user))
                .distinct()
                .select_related("club", "sender"))

    def for_club(self, club: Club) -> QuerySet[Email]:
        return self.get_queryset().filter(club=club).select_related("sender")
