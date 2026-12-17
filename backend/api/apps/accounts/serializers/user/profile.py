"""How users are shown.

* UserMinimalSerializer   a user in lists (members, authors, search).
* UserProfileSerializer   a full profile page (own or someone else's).
* UserUpdateSerializer    what PATCH accounts/me/ accepts.
* UserSessionSerializer   the user inside the auth state.

Counts (follower_count, user_post_count, ...) are annotations from
UserRepository.with_profile_stats(); the model has no query helpers.
Fields about the viewer read `viewer_from(context)` and fall back to
False/None for visitors.
"""
from __future__ import annotations

from typing import Any

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers
from rest_framework.reverse import reverse

from apps.accounts import models
from core.policies.public_access import HideFromVisitorsMixin, viewer_from

from .club_membership import UserClubMembershipSerializer
from .preferences_serializer import UserPreferencesSerializer
from .unavailable import UnavailableUserMixin
from .sessions import RevokeSessionSerializer, UserSessionsSerializer  # noqa: F401  (old import path)


class ProfileEmailSerializer(serializers.Serializer):
    email = serializers.EmailField()
    primary = serializers.BooleanField()
    verified = serializers.BooleanField()


def _media_list_field():
    from apps.media.serializers import MediaListSerializer
    return MediaListSerializer(many=True)


# The component institutes' InstituteAffiliateForUserSerializer produces
# (referenced by name: importing it here would be circular).
_AFFILIATION_LIST = {"type": "array", "items": {
    "$ref": "#/components/schemas/InstituteAffiliateForUser"}}


def _avatar(obj: models.User, context: dict[str, Any] | None = None) -> str | None:
    # A list serializer may have loaded every avatar on the page at once
    # (see prime_users below); otherwise one query for this user.
    primed = (context or {}).get("_avatars")
    if primed is not None and obj.pk in primed:
        return primed[obj.pk] or obj.avatar
    from apps.media.selectors import current_media_url
    return current_media_url(obj, "avatar") or obj.avatar


def _other_viewer(context: dict[str, Any] | None, obj: models.User) -> models.User | None:
    """The signed-in viewer, unless they're looking at themselves."""
    viewer = viewer_from(context)
    if viewer is None or viewer.pk == obj.pk:
        return None
    return viewer


def _visible_status(context: dict[str, Any] | None, obj: models.User) -> str | None:
    """The user's online status, or None when they chose to hide it."""
    from apps.accounts.policies import UserPolicy
    from django.core.exceptions import ObjectDoesNotExist
    try:
        allowed = UserPolicy(viewer_from(context), obj).can_see_online_status()
    except ObjectDoesNotExist:  # no preference row yet: defaults (visible)
        allowed = True
    return obj.status if allowed else None


def _primed_follow(context: dict[str, Any] | None, follower: models.User, following: models.User):
    """(True, status) when prime_users loaded this pair, else (False, None)."""
    ctx = context or {}
    covered = ctx.get("_follow_primed")
    if covered and (follower.pk in covered or following.pk in covered):
        return True, ctx.get("_follows", {}).get((follower.pk, following.pk))
    return False, None


def _is_following(follower: models.User, following: models.User, context: dict[str, Any] | None = None) -> bool:
    known, status = _primed_follow(context, follower, following)
    if known:
        return status == "accepted"
    from apps.connections.models import Follow
    return Follow.is_following(follower, following)


def _follow_status(follower: models.User, following: models.User, context: dict[str, Any] | None = None) -> Any | None:
    known, status = _primed_follow(context, follower, following)
    if known:
        return status
    from apps.connections.models import Follow
    return Follow.get_follow_status(follower, following)


def prime_users(context: dict[str, Any], users: Any) -> None:
    """Load, for a page of users, what UserMinimalSerializer would otherwise
    query one user at a time: the viewer's follows both ways and avatars."""
    from django.contrib.contenttypes.models import ContentType
    from django.db.models import Q

    from apps.connections.models import Follow
    from apps.media.models import Media
    from apps.media.models.enums import MediaStatus

    users = {u.pk: u for u in users if u is not None}
    if not users:
        return
    viewer = viewer_from(context)
    if viewer is not None:
        follows = context.setdefault("_follows", {})
        rows = Follow.objects.filter(
            Q(follower=viewer, following_id__in=users) | Q(
                following=viewer, follower_id__in=users)
        ).values_list("follower_id", "following_id", "status")
        for follower_id, following_id, status in rows:
            follows[(follower_id, following_id)] = status
        context.setdefault("_follow_primed", set()).update(users)

    avatars = context.setdefault("_avatars", {})
    todo = [pk for pk in users if pk not in avatars]
    if todo:
        ct = ContentType.objects.get_for_model(models.User)
        rows = (Media.objects.filter(content_type=ct, object_id__in=[str(pk) for pk in todo], role="avatar",
                                     removed_at__isnull=True, status=MediaStatus.READY)
                .order_by("object_id", "-uploaded_at", "-id"))
        by_id = {str(pk): pk for pk in todo}
        for pk in todo:
            avatars[pk] = None
        for media in rows:
            pk = by_id.get(media.object_id)
            if pk is not None and avatars.get(pk) is None:
                avatars[pk] = media.delivery_url


class UserSessionSerializer(serializers.ModelSerializer):
    """The signed-in user in the auth state."""
    has_usable_password = serializers.SerializerMethodField()

    class Meta:
        model = models.User
        fields = ['id', 'username', 'name', 'email',
                  'avatar', 'has_usable_password', 'status']

    def get_has_usable_password(self, obj: models.User) -> bool:
        return obj.has_usable_password()


class UserUpdateSerializer(serializers.ModelSerializer):
    """The profile fields a user may change themselves (all optional)."""

    class Meta:
        model = models.User
        fields = ['name', 'bio', 'gender',
                  'location', 'website', 'date_of_birth']
        extra_kwargs = {name: {'required': False} for name in fields}

    def validate_name(self, value: str | None) -> str | None:
        value = (value or "").strip()
        return value or None


class UserMinimalSerializer(UnavailableUserMixin, HideFromVisitorsMixin, serializers.ModelSerializer):
    """A user in a list. `email` is only ever the viewer's own.

    A disabled or deleted user comes out as "Unavailable account" with
    `is_unavailable: true` and null id/username/avatar (see unavailable.py).
    """
    visitor_hidden_fields = ("email",)
    id = serializers.UUIDField(read_only=True, allow_null=True)
    username = serializers.CharField(read_only=True, allow_null=True)
    is_unavailable = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()
    is_following = serializers.SerializerMethodField()
    is_followed_by = serializers.SerializerMethodField()
    follow_status = serializers.SerializerMethodField()
    email = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()

    class Meta:
        model = models.User
        fields = ['id', 'username', 'name', 'email', 'avatar', 'status', "is_private",
                  'is_following', 'is_followed_by', 'follow_status', 'is_unavailable']

    def get_is_unavailable(self, obj: models.User) -> bool:
        return False

    def get_email(self, obj: models.User) -> str | None:
        viewer = viewer_from(self.context)
        return obj.email if viewer is not None and viewer.pk == obj.pk else None

    def get_status(self, obj: models.User) -> str | None:
        return _visible_status(self.context, obj)

    def get_avatar(self, obj: models.User) -> str | None:
        return _avatar(obj, self.context)

    def get_is_following(self, obj: models.User) -> bool:
        """Does the viewer follow this user?"""
        viewer = _other_viewer(self.context, obj)
        return _is_following(viewer, obj, self.context) if viewer else False

    def get_is_followed_by(self, obj: models.User) -> bool:
        """Does this user follow the viewer?"""
        viewer = _other_viewer(self.context, obj)
        return _is_following(obj, viewer, self.context) if viewer else False

    def get_follow_status(self, obj: models.User) -> Any | None:
        viewer = _other_viewer(self.context, obj)
        return _follow_status(viewer, obj, self.context) if viewer else None


class UserProfileSerializer(HideFromVisitorsMixin, serializers.ModelSerializer):
    """A full profile. Account details (emails, preferences, birthday, last
    login, pending requests) are only included for the owner."""
    visitor_hidden_fields = (
        "email", "emails", "preferences", "date_of_birth", "last_login",
        "is_status_manual", "status", "last_active", "pending_requests_count",
    )
    owner_only_fields = (
        "email", "emails", "preferences", "date_of_birth", "last_login",
        "is_status_manual", "pending_requests_count",
    )

    preferences = serializers.SerializerMethodField()
    # affiliations = InstituteAffiliateForUserSerializer(
    #     many=True, read_only=True)
    affiliations = serializers.SerializerMethodField()

    # Counts: annotations from UserRepository.with_profile_stats()
    club_count = serializers.IntegerField(read_only=True, default=0)
    user_post_count = serializers.IntegerField(read_only=True, default=0)
    follower_count = serializers.IntegerField(read_only=True, default=0)
    following_count = serializers.IntegerField(read_only=True, default=0)
    pending_requests_count = serializers.IntegerField(
        read_only=True, default=0)

    clubs = serializers.SerializerMethodField()
    clubs_url = serializers.SerializerMethodField()
    media = serializers.SerializerMethodField()
    posts_url = serializers.SerializerMethodField()
    followers_url = serializers.SerializerMethodField()
    following_url = serializers.SerializerMethodField()

    # The viewer's relationship with this user
    is_following = serializers.SerializerMethodField()
    is_followed_by = serializers.SerializerMethodField()
    is_mutual = serializers.SerializerMethodField()
    follow_status = serializers.SerializerMethodField()
    can_view_profile = serializers.SerializerMethodField()

    url = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()
    emails = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()

    class Meta:
        model = models.User
        fields = [
            'id', 'username', 'name', 'email', 'avatar', 'url', 'gender', 'affiliations',
            'emails', 'preferences', 'media', 'bio', 'location', 'website', 'date_of_birth',
            'is_private', 'status', 'is_status_manual',
            'club_count', 'clubs', 'clubs_url',
            'user_post_count', 'posts_url',
            'follower_count', 'following_count', 'pending_requests_count',
            'followers_url', 'following_url',
            'is_following', 'is_followed_by', 'is_mutual', 'follow_status', 'can_view_profile',
            'last_active', 'created_at', 'updated_at', 'last_login',
        ]
        read_only_fields = fields

    def get_status(self, obj: models.User) -> str | None:
        return _visible_status(self.context, obj)

    def _is_owner(self, obj: models.User) -> bool:
        viewer = viewer_from(self.context)
        return viewer is not None and viewer.pk == obj.pk

    def to_representation(self, instance: models.User) -> dict[str, Any]:
        data = super().to_representation(instance)  # strips visitor fields
        if not self._is_owner(instance):
            for name in self.owner_only_fields:
                data.pop(name, None)
        return data

    @extend_schema_field(ProfileEmailSerializer(many=True, allow_null=True))
    def get_emails(self, obj: models.User) -> list[dict] | None:
        if not self._is_owner(obj):
            return None
        from apps.accounts.repositories import UserRepository
        return [
            {'email': a.email, 'primary': a.primary, 'verified': a.verified}
            for a in UserRepository().emails(obj)
        ]

    @extend_schema_field(UserPreferencesSerializer(allow_null=True))
    def get_preferences(self, obj: models.User) -> dict[str, Any] | None:
        if not self._is_owner(obj):
            return None
        preference = getattr(obj, 'preferences', None)
        return UserPreferencesSerializer(preference).data if preference else None

    def get_avatar(self, obj: models.User) -> str | None:
        return _avatar(obj)

    @extend_schema_field(_media_list_field())
    def get_media(self, obj: models.User):
        from apps.media.serializers import MediaListSerializer
        return MediaListSerializer(obj.media.all(), many=True, context=self.context).data

    def _reverse(self, name: str, **kwargs: Any) -> str | None:
        request = self.context.get('request')
        return reverse(name, kwargs=kwargs, request=request) if request else None

    def get_url(self, obj: models.User) -> str | None:
        return self._reverse('accounts:user_details_by_username', username=obj.username)

    def get_clubs_url(self, obj: models.User) -> str | None:
        return self._reverse('accounts:user_clubs', username=obj.username)

    def get_posts_url(self, obj: models.User) -> str | None:
        return self._reverse('accounts:user_posts', user_id=obj.id)

    def get_followers_url(self, obj: models.User) -> str | None:
        request = self.context.get('request')
        return request.build_absolute_uri(f'/api/v1/connections/{obj.id}/followers/') if request else None

    def get_following_url(self, obj: models.User) -> str | None:
        request = self.context.get('request')
        return request.build_absolute_uri(f'/api/v1/connections/{obj.id}/following/') if request else None

    @extend_schema_field(UserClubMembershipSerializer(many=True))
    def get_clubs(self, obj: models.User):
        from apps.clubs.models import Membership
        memberships = (
            Membership.objects.filter(user=obj, left_at__isnull=True)
            .select_related('club').prefetch_related('roles')
        )
        return UserClubMembershipSerializer(memberships, many=True, context=self.context).data

    def get_is_following(self, obj: models.User) -> bool:
        viewer = _other_viewer(self.context, obj)
        return _is_following(viewer, obj) if viewer else False

    def get_is_followed_by(self, obj: models.User) -> bool:
        viewer = _other_viewer(self.context, obj)
        return _is_following(obj, viewer) if viewer else False

    def get_is_mutual(self, obj: models.User) -> bool:
        viewer = _other_viewer(self.context, obj)
        return bool(viewer) and _is_following(viewer, obj) and _is_following(obj, viewer)

    def get_follow_status(self, obj: models.User) -> Any | None:
        viewer = _other_viewer(self.context, obj)
        return _follow_status(viewer, obj) if viewer else None

    def get_can_view_profile(self, obj: models.User) -> bool:
        from apps.accounts.policies import UserPolicy
        request = self.context.get('request')
        return bool(UserPolicy(getattr(request, 'user', None), obj).can_view_profile())

    @extend_schema_field(_AFFILIATION_LIST)
    def get_affiliations(self, obj: models.User) -> list:
        # Imported here: institutes' serializers import this module (circular import).
        from apps.institutes.serializers.affiliates.affiliates_serializer import InstituteAffiliateForUserSerializer
        return InstituteAffiliateForUserSerializer(obj.affiliations.all(), many=True, context=self.context).data
