from apps.media.constants import MAX_MEDIA_SIZE
from django.core.files.uploadedfile import UploadedFile
from apps.clubs.dtos import ClubListFilters
from core.policies.utils import current_user
from requests import Request
from typing import Any
from django.contrib.contenttypes.models import ContentType
from rest_framework import serializers

from apps.posts.models import Post
from apps.interactions.models import (
    Comment,
    Like,
    Share
)
from apps.posts.serializer import PostMediaSerializer
from apps.posts.dtos.createpostdto import PostCreateAttrs
from apps.clubs.models import Club

#: Most files one post can carry.
MAX_FILES_PER_POST = 10


class MultiFileField(serializers.ListField):
    """Several files under one multipart name. Accepts ``media``, ``media[]``
    (axios' default for arrays) and ``media[0]``, ``media[1]``..."""

    def __init__(self, **kwargs):
        kwargs.setdefault("child", serializers.FileField())
        super().__init__(**kwargs)

    def get_value(self, dictionary):
        if hasattr(dictionary, "getlist"):
            files = dictionary.getlist(self.field_name) + dictionary.getlist(f"{self.field_name}[]")
            files = [f for f in files if f not in (None, "")]
            if files:
                return files
        return super().get_value(dictionary)


class PostCreateSerializer(serializers.Serializer):
    content = serializers.CharField(required=False, allow_null=True)
    # New files to upload, in display order.
    media = MultiFileField(required=False, allow_empty=True, max_length=MAX_FILES_PER_POST)
    # The author's earlier uploads to show again, without uploading twice.
    media_ids = serializers.ListField(
        child=serializers.CharField(), required=False, allow_empty=True, max_length=MAX_FILES_PER_POST)
    clubs = serializers.PrimaryKeyRelatedField(
        queryset=Club.objects.all(),
        required=False,
        allow_null=True,
        many=True
    )

    class Meta:
        # model = Post
        fields = [
            # 'id',
            'content',
            'media',
            'media_ids',
            'clubs',
        ]

    def _get_request(self) -> Request | None:
        return self.context.get('request')

    def __init__(self, *args, **kwargs):
        # Importing inside the method to avoid circular imports
        from apps.clubs.services.club.club_service import ClubService
        from apps.clubs.repositories import ClubRepository
        super().__init__(*args, **kwargs)
        # self._club_repository = ClubRepository()
        if self._get_request() and self._get_request().user.is_authenticated:
            # A real queryset: ClubService.list_clubs() returns a cached
            # *list* on a cache hit, which a PrimaryKeyRelatedField can't .get() from.
            self.fields['clubs'].child_relation.queryset = ClubRepository().joined_by(
                current_user(self._get_request()))

    def validate(self, attrs: PostCreateAttrs) -> PostCreateAttrs:
        media: list[UploadedFile] = attrs.get('media') or []
        media_ids: list[str] = attrs.get('media_ids') or []
        if not attrs.get('content') and not media and not media_ids:
            raise serializers.ValidationError("Content or Media is required")
        if len(media) + len(media_ids) > MAX_FILES_PER_POST:
            raise serializers.ValidationError({"media": [f"A post can have at most {MAX_FILES_PER_POST} files."]})

        for file in media:
            if file.size and file.size > MAX_MEDIA_SIZE:
                raise serializers.ValidationError({"media": [f"{file.name} is too large. Maximum size is {MAX_MEDIA_SIZE // (1024 * 1024)}MB"]})

        return PostCreateAttrs(
            content=attrs.get('content'),
            media=media,
            media_ids=media_ids,
            clubs=attrs.get('clubs'),
        )
