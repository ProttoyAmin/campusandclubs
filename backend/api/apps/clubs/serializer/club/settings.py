"""Serializers for the club settings page (`/clubs/<pk>/settings/...`)."""
from rest_framework import serializers

from apps.clubs.models import Club, ClubPreference, ClubStatus, ClubAccess, MembershipScope, Visibility
from apps.clubs.models.enums import ApplicationDecision
from apps.clubs.serializer.club.club_details import ClubPreferenceSerializer


class ClubPreferenceUpdateSerializer(serializers.ModelSerializer):
    """PATCH settings/preferences/: the notification settings. Joining
    settings are under settings/joining/, features under settings/modules/."""

    class Meta:
        model = ClubPreference
        fields = [
            "notify_on_new_member",
            "notify_on_new_application",
            "notify_on_event_reminder",
        ]


class ClubJoiningSerializer(serializers.Serializer):
    """GET/PATCH settings/joining/: who sees the club, who can join and how,
    in one place. On PATCH any subset may be sent.

    privacy, scope, access   the club itself
    application_decision, allow_reapplication, requires_interview
                                apply while access is "application"
    leave_application           members ask to leave and reviewers decide
    """
    privacy = serializers.ChoiceField(choices=Visibility.choices, required=False)
    scope = serializers.ChoiceField(choices=MembershipScope.choices, required=False)
    access = serializers.ChoiceField(choices=ClubAccess.choices, required=False)
    application_decision = serializers.ChoiceField(choices=ApplicationDecision.choices, required=False)
    allow_reapplication = serializers.BooleanField(required=False)
    requires_interview = serializers.BooleanField(required=False)
    leave_application = serializers.BooleanField(required=False)

    # Read only: what the page needs to explain the choices
    can_limit_scope = serializers.SerializerMethodField()
    waiting_applications = serializers.SerializerMethodField()
    skips_interview = serializers.SerializerMethodField()

    def to_representation(self, club: Club) -> dict:
        prefs = club.preferences
        data = {
            "privacy": club.privacy,
            "scope": club.scope,
            "access": club.access,
            "application_decision": prefs.application_decision,
            "allow_reapplication": prefs.allow_reapplication,
            "requires_interview": prefs.requires_interview,
            "leave_application": prefs.leave_application,
        }
        data["can_limit_scope"] = self.get_can_limit_scope(club)
        data["waiting_applications"] = self.get_waiting_applications(club)
        data["skips_interview"] = self.get_skips_interview(club)
        return data

    def get_can_limit_scope(self, club: Club) -> bool:
        """Only clubs with an institute can be exclusive or intra."""
        return club.origin_id is not None

    def get_waiting_applications(self, club: Club) -> int:
        """Applications still to decide; they stay reviewable after a switch
        away from joining by application."""
        from apps.clubs.models.membership.form.enums import ApplicationStatus
        return club.applications.filter(
            status__in=[ApplicationStatus.PENDING, ApplicationStatus.INTERVIEW_SCHEDULED]).count()

    def get_skips_interview(self, club: Club) -> bool:
        """Auto-accept with interviews on: auto-accepted people skip the interview."""
        prefs = club.preferences
        return prefs.requires_interview and prefs.application_decision == ApplicationDecision.AUTO_ACCEPT


class ClubProfileUpdateSerializer(serializers.ModelSerializer):
    """PATCH settings/profile/: name, about, rules, category and whether
    club posts can be shown outside the club."""

    class Meta:
        model = Club
        fields = ["name", "about", "rules", "category", "allow_public_posts"]
        extra_kwargs = {
            "allow_public_posts": {"required": False},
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
            "allow_public_posts",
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


class ClubModulesUpdateSerializer(serializers.Serializer):
    """PATCH settings/modules/: switch feature modules and rename units.

    {"modules": {"units": true}, "unit_label": "Teams"}
    """
    modules = serializers.DictField(child=serializers.BooleanField(), required=False)
    unit_label = serializers.CharField(max_length=32, required=False, allow_blank=True)
