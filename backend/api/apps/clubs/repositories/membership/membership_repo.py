from apps.clubs.models.enums import JoinMethod
from django.utils import timezone
from apps.clubs.models.membership.membership import Membership


from django.db.models import QuerySet, Prefetch, Count
from core.repositories import BaseRepository
from apps.clubs.models import (
    Membership,
    Club,
    Role,
)
from apps.accounts.models import User


class MembershipRepository(BaseRepository[Membership]):
    """Membership repository class for managing membership operations"""
    model = Membership

    def get_queryset(self) -> QuerySet[Membership]:
        return super().get_queryset()

    def add_role(self, membership: Membership, role: Role, set_as_primary: bool = False) -> Membership:
        membership.roles.add(role)
        if set_as_primary or not membership.primary_role:
            membership.primary_role = role
            membership.save(update_fields=["primary_role"])
        return membership

    def get_membership(self, club: Club, user: User) -> Membership:
        return self.get_queryset().get(club=club, user=user)

    def get_membership_by_role(self, role: Role, club_pk: str) -> QuerySet[Membership]:
        return self.get_queryset().filter(club__id=club_pk, roles__id=role.id)

    def create_membership(
        self,
        club: Club,
        user: User
    ) -> Membership:
        self.create(
            club=club,
            user=user,
            joined_method=JoinMethod.SELF
        )
        return self.get_queryset().get(club=club, user=user)

    def create_membership_from_invite(
        self,
        club: Club,
        user: User,
        join_method: JoinMethod
    ) -> Membership:
        self.create(
            club=club,
            user=user,
            joined_method=join_method
        )
        return self.get_queryset().get(club=club, user=user)

    def admit(
        self,
        club: Club,
        user: User,
        *,
        join_method: JoinMethod,
        application=None,
    ) -> Membership:
        """
        Make `user` an active member: create the row, or reactivate it if
        they left before (one row per user and club). Roles start empty;
        @everyone applies to every active member automatically.
        """
        existing = self.get_queryset().filter(club=club, user=user).first()
        if existing is None:
            membership = self.create(
                club=club,
                user=user,
                joined_method=join_method,
                application=application,
            )
        else:
            membership = existing
            membership.left_at = None
            membership.joined_at = timezone.now()
            membership.joined_method = join_method
            fields = ["left_at", "joined_at", "joined_method"]
            if application is not None:
                membership.application = application
                fields.append("application")
            membership.save(update_fields=fields)

        self.open_period(membership)
        return membership

    # ---- membership periods (history) -------------------------------------

    def open_period(self, membership: Membership):
        """Start a history period for this join (no-op if one is already open)."""
        from apps.clubs.models import MembershipPeriod

        period = MembershipPeriod.objects.filter(membership=membership, left_at__isnull=True).first()
        if period is None:
            period = MembershipPeriod.objects.create(
                membership=membership,
                joined_at=membership.joined_at,
                joined_method=membership.joined_method,
            )
        return period

    def snapshot_roles(self, membership: Membership) -> list[dict]:
        """The member's assigned roles (not @everyone) with their permissions."""
        roles = membership.roles.prefetch_related("permissions").all()
        return [
            {
                "id": str(role.id),
                "name": role.name,
                "color": role.color,
                "is_primary": role.id == membership.primary_role_id,
                "permissions": sorted(p.codename for p in role.permissions.all()),
            }
            for role in roles
        ]

    def snapshot_units(self, membership: Membership) -> list[dict]:
        return [
            {"id": str(link.unit_id), "name": link.unit.name}
            for link in membership.unit_memberships.select_related("unit")
        ]

    def periods_for(self, membership: Membership):
        from apps.clubs.models import MembershipPeriod
        return MembershipPeriod.objects.filter(membership=membership).order_by("-joined_at")

    def get_member_detail(self, club_pk: str, username: str) -> Membership | None:
        """
        One active membership, found by the member's username, with everything the member-details page shows:
        user, roles, departments, and verified institute affiliations with
        their academic profiles.
        """
        from apps.clubs.models import UnitMembership
        from apps.clubs.ranking import get_role_ranker
        from apps.institutes.repositories.affiliate_repo import AffiliateRepository

        return (
            self.get_queryset()
            .filter(user__username=username, club_id=club_pk, left_at__isnull=True)
            .select_related("user", "club", "primary_role", "application")
            .prefetch_related(
                Prefetch(
                    "roles",
                    queryset=get_role_ranker().ranked(Role.objects.all()).prefetch_related("permissions"),
                ),
                Prefetch(
                    "unit_memberships",
                    queryset=UnitMembership.objects.select_related("unit", "unit__head"),
                ),
                Prefetch(
                    "user__affiliations",
                    queryset=AffiliateRepository().verified(),
                    to_attr="verified_affiliations",
                ),
            )
            .first()
        )

    def membership_exists(self, club: Club, user: User) -> bool:
        return self.filter(club=club, user=user, left_at__isnull=True).exists()

    def leave(self, membership: Membership, *, reason=None, leave_application=None) -> None:
        """
        Soft leave: snapshot roles and departments into the open period, close
        it, then clear roles and unit links and set `left_at`. The
        membership row itself is kept for history.
        """
        from apps.clubs.models.enums import LeaveReason

        now = timezone.now()
        period = self.open_period(membership)
        period.roles_snapshot = self.snapshot_roles(membership)
        period.units_snapshot = self.snapshot_units(membership)
        period.left_at = now
        period.left_reason = reason or LeaveReason.LEFT
        period.leave_application = leave_application
        period.save(update_fields=[
            "roles_snapshot", "units_snapshot", "left_at", "left_reason", "leave_application"])

        membership.roles.clear()
        # unit roles too (club-wide ones went with roles.clear() via the mirror)
        membership.role_assignments.all().delete()
        membership.unit_memberships.all().delete()
        self.update(membership, primary_role=None, left_at=now)

    def list_for_club(
        self,
        club: Club,
        *,
        exclude_owner: bool = False,
        role_name: str | None = None,
        search: str | None = None,
        sort_by: str = "joined_at",
        order: str = "desc",
    ) -> QuerySet[Membership]:
        """List memberships for a club with filtering and sorting."""
        from django.db.models import F, Q

        # Disabled accounts are hidden from member lists until they come back.
        qs = self.get_queryset().filter(club=club, user__deactivated_at__isnull=True).select_related(
            "user").prefetch_related("roles")

        if exclude_owner:
            qs = qs.exclude(user_id=F("club__owner_id"))

        if role_name:
            qs = qs.filter(roles__name__iexact=role_name)

        if search:
            qs = qs.filter(
                Q(user__username__icontains=search)
                | Q(user__email__icontains=search)
                | Q(user__name__icontains=search)
            )

        sort_map = {"username": "user__username", "role": "role__name"}
        sort_field = sort_map.get(sort_by, "joined_at")
        if order != "asc":
            sort_field = f"-{sort_field}"
        return qs.order_by(sort_field)
