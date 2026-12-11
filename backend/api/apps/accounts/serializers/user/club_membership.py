from rest_framework import serializers
from rest_framework.request import Request

from apps.clubs.models import Membership, Visibility, Club, ClubStatus


class UserClubMembershipSerializer(serializers.ModelSerializer):
    """Serializer for user's club memberships"""
    from apps.clubs.models import Club, Membership

    id = serializers.CharField(source='club.id', read_only=True)
    name = serializers.CharField(source='club.name', read_only=True)
    slug = serializers.CharField(source='club.slug', read_only=True)
    # club_avatar = serializers.URLField(source='club.avatar', read_only=True)
    is_public = serializers.SerializerMethodField()
    is_visible = serializers.BooleanField(
        source='club.is_visible', read_only=True)
    is_active = serializers.SerializerMethodField()
    role_name = serializers.SerializerMethodField()
    is_owner = serializers.SerializerMethodField()
    role_permissions = serializers.SerializerMethodField()
    club_url = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()
    banner = serializers.SerializerMethodField()

    class Meta:
        model = Membership
        fields = ['id', 'name', 'slug', 'avatar', 'banner', 'is_public', 'is_active',
                  'is_visible', 'club_url', 'is_owner', 'role_name', 'role_permissions', 'joined_at']

    def _get_request(self) -> Request | None:
        return self.context.get('request')

    def get_is_active(self, obj: Membership) -> bool:
        status = obj.club.status
        if status == ClubStatus.ACTIVE:
            return True
        return False

    def get_is_public(self, obj: Membership) -> bool:
        privacy = obj.club.privacy
        if privacy == Visibility.PUBLIC:
            return True
        return False

    def get_club_url(self, obj: Membership) -> str | None:
        request = self._get_request()
        if request:
            return request.build_absolute_uri(f'/api/v1/clubs/{obj.club.id}/')
        return None

    def get_avatar(self, obj: Membership) -> str | None:
        request = self._get_request()
        if obj.club.avatar:
            if request:
                return request.build_absolute_uri(obj.club.avatar)
        else:
            return None

    def get_banner(self, obj: Membership) -> str | None:
        request = self._get_request()
        if obj.club.banner:
            if request:
                return request.build_absolute_uri(obj.club.banner)
        else:
            return None

    def get_is_owner(self, obj: Membership) -> bool:
        request = self._get_request()
        if not (request and request.user.is_authenticated):
            return False
        return obj.club.owner == request.user

    def get_role_name(self, obj: Membership) -> str:
        """Get role name for this membership"""
        if obj.primary_role:
            return obj.primary_role.name
        roles = list(obj.roles.all())
        if roles:
            return roles[0].name
        return "Member"

    def get_role_permissions(self, obj: Membership) -> list[str]:
        """Get combined role permissions for this membership"""
        permissions = set()
        for role in obj.roles.all():
            role_perms = role.get_all_permissions()
            permissions.update(role_perms)
        return sorted(permissions)
