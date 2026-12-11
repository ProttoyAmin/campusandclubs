from rest_framework import serializers

from apps.accounts.models.enums import MessageRequestChoice

from .profile import UserMinimalSerializer


class PrivacySettingsSerializer(serializers.Serializer):
    """GET/PATCH accounts/me/privacy/. PATCH takes any subset."""
    is_private = serializers.BooleanField(
        help_text="Only accepted followers see your posts and profile details.")
    show_active_status = serializers.BooleanField(
        help_text="Others can see when you're online.")
    message_request_choice = serializers.ChoiceField(
        choices=MessageRequestChoice.choices, help_text="Who may start a conversation with you.")
    read_receipts = serializers.BooleanField(
        help_text="Off hides read receipts both ways.")


class BlockedProfileSerializer(serializers.Serializer):
    """A profile the user blocked (connections.Block row)."""
    user = UserMinimalSerializer(source="blocked")
    blocked_at = serializers.DateTimeField(source="created_at")
