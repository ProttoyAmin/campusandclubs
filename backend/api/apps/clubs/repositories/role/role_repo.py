from django.db.models import QuerySet
from core.repositories import BaseRepository
from apps.clubs.models.permission import ClubPermission
from apps.clubs.models import Role, Club
from apps.clubs.ranking import get_role_ranker
from core.constants import DEFAULT_MEMBER_ROLE, DEFAULT_MEMBER_COLOR


class RoleRepository(BaseRepository[Role]):
    model = Role

    def get_or_create_default_owner_role(self, club: Club, permissions: QuerySet[ClubPermission, ClubPermission]) -> Role:

        role, created = self.get_queryset().get_or_create(
            club=club,
            name=Role.DEFAULT_ROLE,
            defaults={"color": Role.DEFAULT_COLOR},
        )

        if created:
            role.permissions.set(permissions)

        return role

    def get_or_create_everyone_role(self, club: Club) -> Role:
        """The club's @everyone role. A new one starts with the registry's
        everyone defaults (e.g. posts.create)."""
        from apps.clubs.permission_registry import everyone_defaults

        role, created = self.get_queryset().get_or_create(
            club=club,
            is_everyone=True,
            defaults={
                "name": Role.EVERYONE_ROLE_NAME,
                "color": Role.EVERYONE_COLOR,
            },
        )
        if created:
            role.permissions.set(ClubPermission.objects.filter(codename__in=everyone_defaults()))
        return role

    def get_or_create_default_member_role(self, club: Club) -> Role:

        role, _ = self.get_queryset().get_or_create(
            club=club,
            name=DEFAULT_MEMBER_ROLE,
            defaults={
                "is_default": True,
                "color": DEFAULT_MEMBER_COLOR,
            },
        )

        return role

    def list_roles(self, club_pk: str) -> QuerySet[Role]:
        """Club roles, highest rank first, @everyone last."""
        return get_role_ranker().ranked(self.model.objects.filter(club__id=club_pk))

    def role_detail_with_members(self, role_id: str) -> Role:
        return self.get_queryset().prefetch_related('memberships').get(id=role_id)
