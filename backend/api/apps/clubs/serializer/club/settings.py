"""Serializers for the club settings page (`/clubs/<pk>/settings/...`)."""
from rest_framework import serializers

from apps.clubs.models import Club, ClubPreference, ClubStatus
from apps.clubs.serializer.club.club_details import ClubPreferenceSerializer


class ClubPreferenceUpdateSerializer(serializers.ModelSerializer):
    """PATCH settings/preferences/: any subset of the preference flags."""

    class Meta:
        model = ClubPreference
        fields = [
            "application_decision",
            "allow_public_posts",
            "allow_reapplication",
            "leave_application",
            "requires_interview",
            "notify_on_new_member",
            "notify_on_new_application",
            "notify_on_event_reminder",
        ]


class ClubProfileUpdateSerializer(serializers.ModelSerializer):
    """PATCH settings/profile/: name, about, rules, category."""

    class Meta:
        model = Club
        fields = ["name", "about", "rules", "category"]
        extra_kwargs = {
            "name": {"required": False},
            "about": {"required": False},
            "rules": {"required": False},
            "category": {"required": False},
        }


class ClubStatusUpdateSerializer(serializers.Serializer):
    """PATCH settings/status/: the owner pauses or reactivates the club."""
    status = serializers.ChoiceField(choices=[ClubStatus.ACTIVE, ClubStatus.PAUSED])


class ClubSettingsSerializer(serializers.ModelSerializer):
    """GET settings/: everything the settings page needs in one call."""
    preferences = ClubPreferenceSerializer(read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True, default=None)
    can_change_status = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()
    banner = serializers.SerializerMethodField()

    class Meta:
        model = Club
        fields = [
            "id", "name", "slug", "about", "rules", "category", "category_name",
            "privacy", "access", "scope", "status", "paused_at", "origin",
            "avatar", "banner", "preferences", "can_change_status",
        ]
        read_only_fields = fields

    @staticmethod
    def _media_url(obj: Club, role) -> str | None:
        from apps.media.selectors import current_media_url
        return current_media_url(obj, role)

    def get_avatar(self, obj: Club) -> str | None:
        from apps.media.models import MediaRole
        return obj.avatar or self._media_url(obj, MediaRole.AVATAR)

    def get_banner(self, obj: Club) -> str | None:
        from apps.media.models import MediaRole
        return obj.banner or self._media_url(obj, MediaRole.BANNER)

    def get_can_change_status(self, obj: Club) -> bool:
        request = self.context.get("request")
        return bool(request and request.user.is_authenticated and obj.owner_id == request.user.pk)
