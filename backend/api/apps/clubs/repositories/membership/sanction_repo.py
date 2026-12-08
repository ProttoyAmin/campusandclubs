from django.db.models import Q, QuerySet
from django.utils import timezone

from apps.accounts.models import User
from apps.clubs.models import Club, MemberSanction
from apps.clubs.models.enums import SanctionType
from core.repositories import BaseRepository


class MemberSanctionRepository(BaseRepository[MemberSanction]):
    model = MemberSanction

    def get_queryset(self) -> QuerySet[MemberSanction]:
        return super().get_queryset().select_related("club", "user", "issued_by", "revoked_by")

    # ---- "active" means: a ban not revoked, or a timeout not revoked and not expired

    @staticmethod
    def _active_q() -> Q:
        now = timezone.now()
        return (
            Q(type=SanctionType.BAN, revoked_at__isnull=True)
            | Q(type=SanctionType.TIMEOUT, revoked_at__isnull=True, expires_at__gt=now)
        )

    def active_ban(self, club: Club, user: User) -> MemberSanction | None:
        if not getattr(user, "is_authenticated", False):
            return None
        return self.get_queryset().filter(
            club=club, user=user, type=SanctionType.BAN, revoked_at__isnull=True).first()

    def active_timeout(self, club: Club, user: User) -> MemberSanction | None:
        if not getattr(user, "is_authenticated", False):
            return None
        return self.get_queryset().filter(
            club=club, user=user, type=SanctionType.TIMEOUT,
            revoked_at__isnull=True, expires_at__gt=timezone.now(),
        ).order_by("-expires_at").first()

    def for_club(
        self,
        club: Club,
        *,
        type: str | None = None,
        active: bool | None = None,
        username: str | None = None,
    ) -> QuerySet[MemberSanction]:
        qs = self.get_queryset().filter(club=club)
        if type:
            qs = qs.filter(type=type)
        if username:
            qs = qs.filter(user__username=username)
        if active is True:
            qs = qs.filter(self._active_q())
        elif active is False:
            qs = qs.exclude(self._active_q())
        return qs.order_by("-created_at")

    def revoke(self, sanction: MemberSanction, *, by: User) -> MemberSanction:
        sanction.revoked_at = timezone.now()
        sanction.revoked_by = by
        sanction.save(update_fields=["revoked_at", "revoked_by"])
        return sanction
