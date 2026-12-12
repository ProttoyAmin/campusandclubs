from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.accounts.serializers.user.profile import UserMinimalSerializer
from apps.accounts.serializers.user.unavailable import serialize_user

from ..models import Follow


class FollowRequestSerializer(serializers.ModelSerializer):
    """A request someone sent you."""
    user = serializers.SerializerMethodField()
    requested_at = serializers.DateTimeField(source="created_at")

    class Meta:
        model = Follow
        fields = ["id", "user", "requested_at"]

    @extend_schema_field(UserMinimalSerializer)
    def get_user(self, obj: Follow) -> dict:
        return serialize_user(UserMinimalSerializer, obj.follower, self.context)


class SentFollowRequestSerializer(FollowRequestSerializer):
    """A request you sent that hasn't been answered."""

    @extend_schema_field(UserMinimalSerializer)
    def get_user(self, obj: Follow) -> dict:
        return serialize_user(UserMinimalSerializer, obj.following, self.context)
