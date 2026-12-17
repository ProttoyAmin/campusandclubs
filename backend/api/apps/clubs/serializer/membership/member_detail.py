from rest_framework import serializers

from apps.accounts.serializers.user.profile import UserMinimalSerializer
from apps.clubs.models import ClubPermission, Membership, UnitMembership, Role
from apps.clubs.ranking import Rank
from apps.institutes.models import AcademicProfile, Department, Institute, InstituteAffiliate


def _rank(rank: Rank) -> dict:
    return {"top": rank.top, "total": rank.total}


class MemberPermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClubPermission
        fields = ["id", "codename", "name", "weight"]


class MemberRoleSerializer(serializers.ModelSerializer):
    permissions = serializers.SerializerMethodField()
    rank = serializers.SerializerMethodField()

    class Meta:
        model = Role
        fields = ["id", "name", "color", "is_default", "is_everyone", "rank", "permissions"]

    def get_permissions(self, obj: Role) -> list[str]:
        return [p.codename for p in sorted(obj.permissions.all(), key=lambda p: p.weight)]

    def get_rank(self, obj: Role) -> dict:
        return _rank(obj.rank)


class MemberUnitSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="unit.id")
    name = serializers.CharField(source="unit.name")
    description = serializers.CharField(source="unit.description")
    is_head = serializers.SerializerMethodField()

    class Meta:
        model = UnitMembership
        fields = ["id", "name", "description", "is_head", "joined_at"]

    def get_is_head(self, obj: UnitMembership) -> bool:
        """True when they hold the unit's lead role there (`unit.lead`)."""
        from apps.clubs.models import RoleAssignment
        from apps.clubs.permission_registry import PermissionCodename as P
        return RoleAssignment.objects.filter(
            membership_id=obj.membership_id, unit_id=obj.unit_id,
            role__permissions__codename=P.UNIT_LEAD).exists()


class InstituteDepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ["id", "name", "code"]


class InstituteSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Institute
        fields = ["id", "name", "code", "country", "logo", "website", "is_verified"]


class AcademicProfileSerializer(serializers.ModelSerializer):
    department = InstituteDepartmentSerializer(read_only=True)

    # Only the member themselves sees these
    PRIVATE_FIELDS = ("academic_email", "cgpa")

    class Meta:
        model = AcademicProfile
        fields = [
            "student_id", "employee_id", "designation", "semester", "batch",
            "graduation_year", "joined_institute_at", "department",
            "academic_email", "cgpa",
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if not self.context.get("is_self"):
            for field in self.PRIVATE_FIELDS:
                data.pop(field, None)
        return data


class MemberAffiliationSerializer(serializers.ModelSerializer):
    institute = InstituteSummarySerializer(read_only=True)
    academic_profile = serializers.SerializerMethodField()

    class Meta:
        model = InstituteAffiliate
        fields = ["id", "role", "status", "is_active", "verified_at", "institute", "academic_profile"]

    def get_academic_profile(self, obj: InstituteAffiliate):
        try:
            profile = obj.academic_profile
        except AcademicProfile.DoesNotExist:
            return None
        if profile.deleted_at:
            return None
        return AcademicProfileSerializer(profile, context=self.context).data


class MemberDetailSerializer(serializers.ModelSerializer):
    """Everything about one club member, looked up by membership id."""

    user = serializers.SerializerMethodField()
    is_owner = serializers.BooleanField(read_only=True)
    rank = serializers.SerializerMethodField()
    primary_role = serializers.SerializerMethodField()
    roles = MemberRoleSerializer(many=True, read_only=True)
    everyone_role = serializers.SerializerMethodField()
    permissions = serializers.SerializerMethodField()
    units = MemberUnitSerializer(source="unit_memberships", many=True, read_only=True)
    affiliations = serializers.SerializerMethodField()
    # Every stint in this club, newest first (roles snapshotted when each ended)
    periods = serializers.SerializerMethodField()

    class Meta:
        model = Membership
        fields = [
            "id", "joined_at", "joined_method", "is_owner", "rank",
            "user", "primary_role", "roles", "everyone_role", "permissions",
            "units", "affiliations", "periods",
        ]

    def get_periods(self, obj: Membership):
        from apps.clubs.serializer.membership.leave import MembershipPeriodSerializer
        return MembershipPeriodSerializer(obj.periods.order_by("-joined_at"), many=True).data

    def _child_context(self, obj: Membership) -> dict:
        request = self.context.get("request")
        viewer_id = getattr(getattr(request, "user", None), "id", None)
        return {**self.context, "is_self": viewer_id == obj.user_id}

    def get_user(self, obj: Membership):
        return UserMinimalSerializer(obj.user, context=self.context).data

    def get_rank(self, obj: Membership) -> dict:
        return _rank(obj.rank)

    def get_primary_role(self, obj: Membership):
        role = obj.display_role
        return {"id": str(role.id), "name": role.name, "color": role.color} if role else None

    def get_everyone_role(self, obj: Membership):
        role = obj.club.roles.filter(is_everyone=True).prefetch_related("permissions").first()
        return MemberRoleSerializer(role).data if role else None

    def get_permissions(self, obj: Membership):
        """What the member can actually do: roles + @everyone, or everything for the owner."""
        if obj.is_owner:
            perms = ClubPermission.objects.all()
        else:
            perms = obj.permission_queryset()
        return MemberPermissionSerializer(perms.order_by("weight"), many=True).data

    def get_affiliations(self, obj: Membership):
        affiliations = getattr(obj.user, "verified_affiliations", None)
        if affiliations is None:
            from apps.institutes.repositories.affiliate_repo import AffiliateRepository
            affiliations = AffiliateRepository().verified().filter(user=obj.user)
        return MemberAffiliationSerializer(affiliations, many=True, context=self._child_context(obj)).data
