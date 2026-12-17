"""Units (departments, teams...): read shapes and write inputs."""
import re

from rest_framework import serializers

from apps.accounts.serializers.user.profile import UserMinimalSerializer
from apps.clubs.models import ClubUnit, Membership, Role

HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")


class UnitMemberBriefSerializer(serializers.ModelSerializer):
    """A member as shown on a unit: who they are, not what they hold."""
    user_id = serializers.UUIDField(source="user.id", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)
    user = serializers.SerializerMethodField()

    class Meta:
        model = Membership
        fields = ["id", "user_id", "username", "user"]

    def get_user(self, obj: Membership):
        return UserMinimalSerializer(obj.user, context=self.context).data


class UnitRoleBriefSerializer(serializers.ModelSerializer):
    is_unit_lead = serializers.SerializerMethodField()

    class Meta:
        model = Role
        fields = ["id", "name", "color", "scope", "is_unit_lead"]

    def get_is_unit_lead(self, obj: Role) -> bool:
        return any(p.codename == "unit.lead" for p in obj.permissions.all())


class UnitSerializer(serializers.ModelSerializer):
    """One unit in the club's tree. The list view fills `depth`,
    `member_count`, `lead` and `my_permissions` from the service."""
    parent = serializers.PrimaryKeyRelatedField(read_only=True)
    depth = serializers.SerializerMethodField()
    member_count = serializers.SerializerMethodField()
    lead = serializers.SerializerMethodField()
    my_permissions = serializers.SerializerMethodField()
    is_archived = serializers.SerializerMethodField()

    class Meta:
        model = ClubUnit
        fields = [
            "id", "name", "description", "color", "parent", "depth",
            "member_count", "lead", "my_permissions", "is_archived",
            "archived_at", "created_at", "updated_at",
        ]
        read_only_fields = fields

    def get_depth(self, obj) -> int:
        return getattr(obj, "depth", 1)

    def get_member_count(self, obj) -> int:
        count = getattr(obj, "member_count", None)
        if count is None:
            count = obj.member_links.filter(membership__left_at__isnull=True).count()
        return count

    def get_lead(self, obj):
        leads = self.context.get("leads") or {}
        lead = leads.get(obj.pk)
        return UnitMemberBriefSerializer(lead, context=self.context).data if lead else None

    def get_my_permissions(self, obj) -> list[str]:
        perms = (self.context.get("viewer_permissions") or {}).get(obj.pk)
        return sorted(perms) if perms else []

    def get_is_archived(self, obj) -> bool:
        return obj.archived_at is not None


class UnitWriteSerializer(serializers.Serializer):
    """POST (name required) and PATCH (any field) for a unit."""
    name = serializers.CharField(max_length=100)
    description = serializers.CharField(required=False, allow_blank=True)
    color = serializers.CharField(required=False, allow_blank=True, max_length=7)
    parent = serializers.IntegerField(required=False, allow_null=True)

    def validate_color(self, value: str) -> str:
        if value and not HEX_COLOR.match(value):
            raise serializers.ValidationError("Use a hex colour like #3B82F6.")
        return value


class UnitMembersInSerializer(serializers.Serializer):
    user_ids = serializers.ListField(child=serializers.UUIDField(), min_length=1)


class UnitLeadSerializer(serializers.Serializer):
    user_id = serializers.UUIDField(allow_null=True)


class UnitMemberRowSerializer(serializers.Serializer):
    """A row of GET units/<id>/members/."""
    membership = UnitMemberBriefSerializer()
    joined_at = serializers.DateTimeField()
    roles = UnitRoleBriefSerializer(many=True)
    is_lead = serializers.BooleanField()
