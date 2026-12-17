from apps.clubs.models.club.club import _ALLOWED_ACCESS
from django.core.exceptions import ValidationError
from apps.clubs.models import ClubAccess
from apps.clubs.models import MembershipScope
from apps.clubs.models import Visibility
from apps.clubs.dtos.club_create import ClubCreateDTO
from typing import Any, Mapping, TypedDict
from django.urls import reverse
from rest_framework import serializers
from rest_framework.request import Request


from apps.clubs.models import Club, Membership, Role, ClubPreference
from apps.accounts.models import User
from apps.accounts.serializers.user.profile import UserMinimalSerializer
from apps.clubs.serializer.membership.m_serializers import MembershipApplicationSerializer
from apps.clubs.models.permission import ClubPermission


class OwnerDetails(TypedDict):
    id: int
    username: str
    profile_picture: str | None


class UserRoleDetails(TypedDict):
    id: int
    name: str
    permissions: list[str]


class ClubPreferenceSerializer(serializers.ModelSerializer):
    # True when auto-accept is on together with requires_interview: auto-accepted
    # applicants skip the interview, so the settings page can warn the admin.
    skips_interview = serializers.SerializerMethodField()

    class Meta:
        model = ClubPreference
        fields = '__all__'

    def get_skips_interview(self, obj: ClubPreference) -> bool:
        from apps.clubs.models.enums import ApplicationDecision
        return obj.requires_interview and obj.application_decision == ApplicationDecision.AUTO_ACCEPT


class ClubUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Club
        fields = [
            'privacy',
            'access', 'status', 'scope',
        ]
        partial = True


class ClubDetailSerializer(serializers.ModelSerializer):
    id = serializers.CharField(read_only=True)
    origin = serializers.SerializerMethodField()
    owner = serializers.PrimaryKeyRelatedField(read_only=True)
    owner_details = serializers.SerializerMethodField()
    total_members = serializers.SerializerMethodField()
    total_posts = serializers.SerializerMethodField()
    total_events = serializers.SerializerMethodField()
    user_role = serializers.SerializerMethodField()

    me_permissions = serializers.SerializerMethodField()
    # Modules that are on ("applications", "interviews", "leave_requests", "units")
    modules = serializers.SerializerMethodField()
    # unit id -> what the viewer may do there beyond me_permissions (units on only)
    me_unit_permissions = serializers.SerializerMethodField()
    is_member = serializers.SerializerMethodField()
    is_owner = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()
    banner = serializers.SerializerMethodField()
    media = serializers.SerializerMethodField()

    is_public = serializers.SerializerMethodField()
    application = serializers.SerializerMethodField()
    preferences = ClubPreferenceSerializer()
    has_applied = serializers.SerializerMethodField()
    has_withdrawn = serializers.SerializerMethodField()
    is_rejected = serializers.SerializerMethodField()

    url = serializers.SerializerMethodField()
    members_url = serializers.SerializerMethodField()
    posts_url = serializers.SerializerMethodField()
    events_url = serializers.SerializerMethodField()
    leave_url = serializers.SerializerMethodField()
    join_url = serializers.SerializerMethodField()

    class Meta:
        model = Club
        fields = [
            'id', 'name', 'origin', 'slug', 'about', 'avatar', 'banner', 'media', 'privacy',
            'is_public', 'allow_public_posts', 'rules', 'owner', 'owner_details',
            'total_members', 'total_posts', 'total_events', 'access', 'status', 'scope', 'category', 'application', 'has_applied', 'has_withdrawn', 'is_rejected',
            'user_role', 'me_permissions', 'me_unit_permissions', 'modules', 'is_member', 'is_owner', 'preferences',
            'url', 'members_url', 'posts_url', 'events_url', 'leave_url', 'join_url',
            'created_at', 'updated_at', 'active_since', 'archived_at', 'suspended_at',
        ]

    def _get_request(self) -> Request | None:
        if 'request' in self.context:
            return self.context.get('request')
        return None

    def get_owner_details(self, obj: Club) -> UserMinimalSerializer:
        owner: User = obj.owner
        return UserMinimalSerializer(owner, context=self.context).data

    def get_origin(self, obj: Club):
        if obj.origin:
            return {
                'id': obj.origin.id,
                'name': obj.origin.name,
                'code': obj.origin.code
            }
        return None

    def get_me_permissions(self, obj: Club) -> list[str]:
        request = self._get_request()
        if not (request and request.user.is_authenticated):
            return []

        member = obj.memberships.filter(
            user=request.user).select_related('club').first()
        return member.user_permissions() if member else []

    def get_me_unit_permissions(self, obj: Club) -> dict[str, list[str]]:
        from apps.clubs import units as unit_rules
        from apps.clubs.modules import is_enabled
        from apps.clubs.permission_registry import Module

        request = self._get_request()
        if not (request and request.user.is_authenticated) or not is_enabled(obj, Module.UNITS):
            return {}
        member = obj.memberships.filter(
            user=request.user, left_at__isnull=True).select_related('club').first()
        if member is None:
            return {}
        units = obj.units.filter(
            archived_at__isnull=True).select_related('parent')
        return {str(k): v for k, v in unit_rules.permissions_by_unit(member, units).items()}

    def get_modules(self, obj: Club) -> list[str]:
        from apps.clubs.modules import enabled_modules
        return sorted(enabled_modules(obj))

    def get_is_owner(self, obj: Club) -> bool:
        request = self._get_request()
        if not (request and request.user.is_authenticated):
            return False
        return obj.owner == request.user

    def get_avatar(self, obj: Club):
        if obj.avatar:
            return obj.avatar

        from apps.media.models import MediaRole
        from apps.media.selectors import current_media_url
        return current_media_url(obj, MediaRole.AVATAR)

    def get_banner(self, obj: Club):
        from apps.media.models import MediaRole
        from apps.media.selectors import current_media_url
        return current_media_url(obj, MediaRole.BANNER)

    def get_media(self, obj: Club):
        from apps.media.serializers import MediaListSerializer
        media = obj.media.all()
        return MediaListSerializer(media, many=True, context=self.context).data

    def get_is_public(self, obj: Club) -> bool:
        return obj.privacy == 'public'

    def get_url(self, obj: Club) -> str:
        request = self._get_request()
        assert request is not None
        return request.build_absolute_uri(reverse('clubs:club_info', kwargs={'pk': obj.pk}))

    def get_members_url(self, obj: Club) -> str:
        request = self._get_request()
        assert request is not None
        return request.build_absolute_uri(reverse('clubs:list_members', kwargs={'pk': obj.pk}))

    def get_posts_url(self, obj: Club) -> str:
        request = self._get_request()
        assert request is not None
        return request.build_absolute_uri(reverse('clubs:list_posts', kwargs={'pk': obj.pk}))

    def get_events_url(self, obj: Club) -> str:
        request = self._get_request()
        assert request is not None
        return request.build_absolute_uri(reverse('clubs:list_events', kwargs={'pk': obj.pk}))

    def get_leave_url(self, obj: Club) -> str:
        request = self._get_request()
        assert request is not None
        return request.build_absolute_uri(reverse('clubs:leave_club', kwargs={'pk': obj.pk}))

    def get_join_url(self, obj: Club) -> str:
        request = self._get_request()
        assert request is not None
        return request.build_absolute_uri(reverse('clubs:join_club', kwargs={'pk': obj.pk}))

    def get_total_members(self, obj: Club) -> int:
        return getattr(obj, 'total_members', obj.members.count())

    def get_total_posts(self, obj: Club) -> int:
        return obj.posts.count()

    def get_total_events(self, obj: Club) -> int:
        return obj.events.count()

    def get_user_role(self, obj: Club) -> UserRoleDetails | None:
        request = self._get_request()
        if not (request and request.user.is_authenticated):
            return None

        memberships: list[Membership]
        if hasattr(obj, 'user_memberships'):
            memberships = obj.user_memberships  # type: ignore[attr-defined]
        else:
            memberships = list[Membership](
                Membership.objects.filter(
                    user=request.user, club=obj
                ).prefetch_related('roles')
            )

        membership = memberships[0] if memberships else None
        if membership and membership.roles.exists():
            # type: ignore[assignment]
            roles: list[Role] = membership.roles.all()
            return [
                {
                    'id': role.id,
                    'name': role.name,
                    'permissions': list[str](role.get_all_permissions()),
                } for role in roles
            ]
        return None

    def get_is_member(self, obj: Club) -> bool:
        request = self._get_request()

        if not (request and request.user.is_authenticated):
            return False

        if hasattr(obj, 'user_memberships'):
            return bool(obj.user_memberships)  # type: ignore[attr-defined]
        return Membership.objects.filter(
            user=request.user, club=obj, left_at__isnull=True
        ).exists()

    def get_application(self, obj: Club):
        from core.policies.utils import current_user
        from apps.clubs.repositories import MembershipApplicationRepository
        request = self._get_request()

        if not (request and request.user.is_authenticated):
            return None

        application = MembershipApplicationRepository().get_membership_application_for_user(
            club=obj, applicant=current_user(request)
        )

        if application is None:
            return {
                'status': None
            }
        return MembershipApplicationSerializer(application).data

    def get_has_applied(self, obj: Club) -> bool:
        from core.policies.utils import current_user
        from apps.clubs.repositories import MembershipApplicationRepository
        from apps.clubs.serializer.membership import MembershipApplicationSerializer
        request = self._get_request()
        if not (request and request.user.is_authenticated):
            return False

        application = MembershipApplicationRepository().get_membership_application_for_user(
            club=obj, applicant=current_user(request)
        )

        return application is not None and application.status == 'pending'

    def get_has_withdrawn(self, obj: Club) -> bool:
        from core.policies.utils import current_user
        from apps.clubs.repositories import MembershipApplicationRepository
        request = self._get_request()
        if not (request and request.user.is_authenticated):
            return False

        has_withdrawn = MembershipApplicationRepository().has_application_withdrawn_by_user(
            club=obj, applicant=current_user(request)
        )

        return has_withdrawn

    def get_is_rejected(self, obj: Club) -> bool:
        from core.policies.utils import current_user
        from apps.clubs.repositories import MembershipApplicationRepository
        request = self._get_request()
        if not (request and request.user.is_authenticated):
            return False

        is_rejected = MembershipApplicationRepository().is_application_rejected_for_user(
            club=obj, applicant=current_user(request)
        )

        return is_rejected
