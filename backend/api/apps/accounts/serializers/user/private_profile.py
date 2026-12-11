from typing import Any

from rest_framework import serializers

from apps.accounts import models

from .profile import _avatar, _follow_status, _is_following, _other_viewer, _visible_status


class PrivateUserSerializer(serializers.ModelSerializer):
    """The preview of a profile the viewer may not see in full."""

    avatar = serializers.SerializerMethodField()
    following_count = serializers.IntegerField(read_only=True, default=0)
    follower_count = serializers.IntegerField(read_only=True, default=0)
    user_post_count = serializers.IntegerField(read_only=True, default=0)
    is_following = serializers.SerializerMethodField()
    follow_status = serializers.SerializerMethodField()
    can_view_profile = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()

    class Meta:
        model = models.User
        fields = [
            "id", "username", "name", "avatar",
            "following_count", "follower_count", "user_post_count", "status", "created_at",
            "is_private", "is_following", "follow_status", "can_view_profile",
        ]
        read_only_fields = fields

    def get_avatar(self, obj: models.User) -> str | None:
        return _avatar(obj)

    def get_status(self, obj: models.User) -> str | None:
        return _visible_status(self.context, obj)

    def get_is_following(self, obj: models.User) -> bool:
        viewer = _other_viewer(self.context, obj)
        return _is_following(viewer, obj) if viewer else False

    def get_follow_status(self, obj: models.User) -> Any | None:
        viewer = _other_viewer(self.context, obj)
        return _follow_status(viewer, obj) if viewer else None

    def get_can_view_profile(self, obj: models.User) -> bool:
        # Only ever rendered when the answer is no.
        return False
