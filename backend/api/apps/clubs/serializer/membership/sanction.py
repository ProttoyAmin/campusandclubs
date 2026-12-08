from rest_framework import serializers

from apps.accounts.serializers.user.profile import UserMinimalSerializer
from apps.clubs.models import MemberSanction


class MemberSanctionSerializer(serializers.ModelSerializer):
    user = UserMinimalSerializer(read_only=True)
    issued_by = UserMinimalSerializer(read_only=True)
    revoked_by = UserMinimalSerializer(read_only=True)
    is_active = serializers.BooleanField(read_only=True)

    class Meta:
        model = MemberSanction
        fields = [
            "id", "type", "user", "reason", "issued_by", "created_at",
            "expires_at", "revoked_at", "revoked_by", "is_active",
        ]
        read_only_fields = fields


class SanctionReasonSerializer(serializers.Serializer):
    """Body for kick and ban."""
    reason = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")


class TimeoutSerializer(SanctionReasonSerializer):
    """Body for a timeout: how long, in minutes (1 minute to 28 days)."""
    duration_minutes = serializers.IntegerField(min_value=1, max_value=28 * 24 * 60)


class MySanctionStatusSerializer(serializers.Serializer):
    """The viewer's own ban / timeout in a club."""
    is_banned = serializers.SerializerMethodField()
    ban_reason = serializers.SerializerMethodField()
    is_timed_out = serializers.SerializerMethodField()
    timeout_until = serializers.SerializerMethodField()
    timeout_reason = serializers.SerializerMethodField()

    def get_is_banned(self, obj) -> bool:
        return obj["ban"] is not None

    def get_ban_reason(self, obj) -> str | None:
        return obj["ban"].reason if obj["ban"] else None

    def get_is_timed_out(self, obj) -> bool:
        return obj["timeout"] is not None

    def get_timeout_until(self, obj):
        return obj["timeout"].expires_at if obj["timeout"] else None

    def get_timeout_reason(self, obj) -> str | None:
        return obj["timeout"].reason if obj["timeout"] else None
