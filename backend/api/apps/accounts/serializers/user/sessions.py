from rest_framework import serializers

from apps.accounts import models


class UserSessionsSerializer(serializers.ModelSerializer):
    """A row of the signed-in devices list. `is_active` marks this device."""
    is_active = serializers.SerializerMethodField()

    class Meta:
        model = models.UserSession
        fields = ["id", "kind", "is_active", "ip_address", "browser", "os", "device_type",
                  "created_at", "last_seen_at"]
        read_only_fields = fields

    def get_is_active(self, obj: models.UserSession) -> bool:
        request = self.context.get("request")
        session = getattr(request, "session", None)
        return bool(session is not None and obj.session_key and obj.session_key == session.session_key)


class RevokeSessionSerializer(serializers.Serializer):
    id = serializers.IntegerField()
