from rest_framework import serializers

from apps.notifications.models.enums import NotificationVerb


class NotificationListParamsSerializer(serializers.Serializer):
    """Query string of GET /notifications/ (?verb=like&unread=true)."""

    verb = serializers.ChoiceField(choices=NotificationVerb.choices, required=False)
    unread = serializers.BooleanField(required=False, allow_null=True, default=None)
