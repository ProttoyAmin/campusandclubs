# serializers.py
from rest_framework import serializers as rest_serializers
from django.urls import reverse
from django.utils.text import slugify
from django.db.models import Value
from django.db.models.functions import Lower, Replace
from django.conf import settings
from . import models
from apps.institutes.models import Institute
import mimetypes

MAX_SIZE = 5 * 1024 * 1024


from apps.accounts.serializers.user.unavailable import is_unavailable

class RoleSerializer(rest_serializers.ModelSerializer):
    id = rest_serializers.CharField(read_only=True)
    user_count = rest_serializers.SerializerMethodField()

    class Meta:
        model = models.Role
        fields = [
            'id', 'name', 'permissions', 'is_default', 'is_everyone',
            'color', 'user_count'
        ]
        read_only_fields = ['id']

    def get_user_count(self, obj):
        """Get count of users with this role"""
        return obj.user_count() if hasattr(obj, 'user_count') else 0


class DemoSerializer(rest_serializers.ModelSerializer):
    class Meta:
        model = models.Club
        fields = "__all__"


class EventSerializer(rest_serializers.ModelSerializer):
    id = rest_serializers.IntegerField(read_only=True)
    creator_username = rest_serializers.SerializerMethodField()
    creator_id = rest_serializers.SerializerMethodField()
    creator_profile_picture = rest_serializers.SerializerMethodField()
    creator_is_unavailable = rest_serializers.SerializerMethodField()
    club_id = rest_serializers.IntegerField(read_only=True)
    club_name = rest_serializers.CharField(source='club.name', read_only=True)
    club_origin = rest_serializers.CharField(
        source='club.origin', read_only=True)
    participant_count = rest_serializers.IntegerField(read_only=True)
    is_full = rest_serializers.BooleanField(read_only=True)
    is_participant = rest_serializers.SerializerMethodField()
    can_edit = rest_serializers.SerializerMethodField()

    class Meta:
        model = models.Event
        fields = [
            'id', 'slug', 'club_id', 'club_name', 'club_origin',
            'creator_id', 'creator_username', 'creator_profile_picture', 'creator_is_unavailable',
            'title', 'description', 'location', 'start_time', 'end_time',
            'status', 'max_participants', 'participant_count', 'is_full',
            'is_participant', 'can_edit', 'image', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'slug', 'creator', 'participant_count',
                            'is_full', 'created_at', 'updated_at']

    # A disabled or deleted creator is shown as "Unavailable account".
    def get_creator_is_unavailable(self, obj) -> bool:
        return is_unavailable(obj.creator)

    def get_creator_id(self, obj):
        return None if is_unavailable(obj.creator) else obj.creator.id

    def get_creator_username(self, obj):
        return None if is_unavailable(obj.creator) else obj.creator.username

    def get_creator_profile_picture(self, obj):
        request = self.context.get('request')
        if is_unavailable(obj.creator):
            return None
        if obj.creator.profile_picture:
            return request.build_absolute_uri(obj.creator.profile_picture.url)
        return None

    def get_is_participant(self, obj):
        request = self.context.get('request')
        if not (request and request.user.is_authenticated):
            return False
        if hasattr(obj, 'user_is_participant'):
            return obj.user_is_participant
        return obj.participants.filter(id=request.user.id).exists()

    def get_can_edit(self, obj):
        request = self.context.get('request')
        if not (request and request.user.is_authenticated):
            return False
        if obj.creator == request.user:
            return True
        membership = models.Membership.objects.filter(
            user=request.user, club=obj.club
        ).select_related('club').first()
        return bool(membership and membership.has_permission('manage_events'))


# ============= NEW SERIALIZERS =============

class RoleCreateUpdateSerializer(rest_serializers.ModelSerializer):
    """Serializer for creating/updating roles"""
    class Meta:
        model = models.Role
        fields = [
            'name', 'permissions', 'color', 'is_default'
        ]

    def validate_name(self, value):
        """Ensure role name is unique within club"""
        club = self.context.get('club')
        if value and value.strip().lower() == models.Role.EVERYONE_ROLE_NAME and not getattr(self.instance, "is_everyone", False):
            raise rest_serializers.ValidationError(
                f'"{models.Role.EVERYONE_ROLE_NAME}" is reserved.')
        if club and value:

            if not value or value.strip() == '':
                raise rest_serializers.ValidationError(
                    "Role name cannot be empty")
            if len(value.strip()) < 2:
                raise rest_serializers.ValidationError(
                    "Role name must be at least 2 characters long")
            if len(value.strip()) > 50:
                raise rest_serializers.ValidationError(
                    "Role name cannot exceed 50 characters")

            # Check case-insensitive uniqueness
            existing = models.Role.objects.filter(
                club=club,
                name__iexact=value
            ).exclude(id=getattr(self.instance, 'id', None))

            if existing.exists():
                raise rest_serializers.ValidationError(
                    f'A role with name "{value}" already exists in this club.'
                )
        return value


class ClubMemberUpdateSerializer(rest_serializers.Serializer):
    """Serializer for updating club members"""
    role_id = rest_serializers.IntegerField(required=False)
    role_name = rest_serializers.CharField(required=False)

    def validate(self, attrs):
        role_id = attrs.get('role_id')
        role_name = attrs.get('role_name')

        if not role_id and not role_name:
            raise rest_serializers.ValidationError(
                "Either role_id or role_name must be provided"
            )

        if role_id and role_name:
            raise rest_serializers.ValidationError(
                "Provide either role_id or role_name, not both"
            )

        return attrs
