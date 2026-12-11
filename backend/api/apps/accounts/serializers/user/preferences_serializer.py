from rest_framework import serializers

from apps.accounts.models import UserPreference


class UserPreferencesSerializer(serializers.ModelSerializer):
    """GET/PATCH accounts/me/preference/. Privacy settings (online status,
    messages, read receipts) are in PrivacySettingsSerializer."""

    class Meta:
        model = UserPreference
        fields = ["show_in_search", "default_post_visibility", "updated_at"]
        read_only_fields = ["updated_at"]
