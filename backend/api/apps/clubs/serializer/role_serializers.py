from rest_framework import serializers
from apps.clubs.models import Role
from apps.clubs.serializer.membership.m_serializers import MembershipSerializer, MembershipMinimalSerializer


class RoleSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(read_only=True)
    user_count = serializers.SerializerMethodField(read_only=True)
    rank = serializers.SerializerMethodField(read_only=True)
    # Holds unit.lead: given only through a unit's lead picker.
    is_unit_lead = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Role
        fields = [
            'id', 'name', 'permissions', 'is_default', 'is_everyone',
            'color', 'user_count', 'rank', 'scope', 'is_unit_lead',
        ]
        # scope: "club", "unit" or "any". Set once on create (POST body "scope").
        read_only_fields = ['id', 'scope']

    def get_rank(self, obj) -> dict:
        rank = obj.rank
        return {'top': rank.top, 'total': rank.total}

    def get_is_unit_lead(self, obj) -> bool:
        return any(p.codename == 'unit.lead' for p in obj.permissions.all())

    def get_user_count(self, obj):
        """Get count of users with this role"""
        return obj.user_count() if hasattr(obj, 'user_count') else 0


class RoleDetailSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(read_only=True)
    user_count = serializers.SerializerMethodField(read_only=True)
    rank = serializers.SerializerMethodField(read_only=True)
    memberships = serializers.SerializerMethodField(read_only=True)
    permissions = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Role
        fields = [
            'id', 'name', 'permissions', 'is_default', 'is_everyone',
            'color', 'user_count', 'rank', 'memberships', 'scope',
        ]
        read_only_fields = ['id', 'scope']

    def get_memberships(self, obj: Role):
        return MembershipMinimalSerializer(obj.memberships, many=True).data

    def get_permissions(self, obj: Role):
        return [
            {
                "id": permission.id,
                "codename": permission.codename,
                "name": permission.name,
                "weight": permission.weight,

            } for permission in obj.permissions.order_by('weight')
        ]

    def get_rank(self, obj) -> dict:
        rank = obj.rank
        return {'top': rank.top, 'total': rank.total}

    def get_user_count(self, obj):
        """Get count of users with this role"""
        return obj.user_count() if hasattr(obj, 'user_count') else 0


class RoleAssignSerializer(serializers.Serializer):
    member_ids = serializers.ListField(
        child=serializers.UUIDField(), min_length=1
    )
    # Set for a unit role: give or take it inside that unit only.
    unit_id = serializers.IntegerField(required=False, allow_null=True)
