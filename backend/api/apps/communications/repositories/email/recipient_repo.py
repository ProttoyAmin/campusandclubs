from django.db import transaction
from datetime import timedelta

from django.db.models import F, Q
from django.utils import timezone

from apps.communications.models import Email, EmailRecipient, EmailRecipientStatus
from core.repositories import BaseRepository

#: recipients a send (or a retry) still has to deal with
SENDABLE = (EmailRecipientStatus.PENDING, EmailRecipientStatus.FAILED)
#: a recipient left SENDING this long belongs to a worker that died mid-send
STALE_SENDING_AFTER = timedelta(minutes=15)


def _sendable() -> Q:
    stale = Q(status=EmailRecipientStatus.SENDING, updated_at__lt=timezone.now() - STALE_SENDING_AFTER)
    return Q(status__in=SENDABLE) | stale


class EmailRecipientRepository(BaseRepository[EmailRecipient]):
    model = EmailRecipient

    def sendable_ids(self, email: Email) -> list[int]:
        return list(self.get_queryset().filter(_sendable(), email=email).order_by("id").values_list("id", flat=True))

    def claim(self, ids: list[int]) -> list[EmailRecipient]:
        """Mark the still-sendable ones of `ids` SENDING and return them. Rows
        are locked while claimed, so two workers handed the same ids never
        both send one (on Postgres; SQLite has no row locks)."""
        with transaction.atomic():
            claimed = list(self.get_queryset().filter(_sendable(), id__in=ids)
                           .select_for_update(skip_locked=True)
                           .values_list("id", flat=True))
            self.filter(id__in=claimed).update(
                status=EmailRecipientStatus.SENDING, attempts=F("attempts") + 1, updated_at=timezone.now())
        return list(self.filter(id__in=claimed).select_related("email").order_by("id"))

    def by_provider_message_id(self, message_id: str) -> EmailRecipient | None:
        return self.filter(provider_message_id=message_id).select_related("email").first()

    def status_counts(self, email: Email) -> dict[str, int]:
        counts: dict[str, int] = {}
        for status in self.filter(email=email).values_list("status", flat=True):
            counts[status] = counts.get(status, 0) + 1
        return counts
