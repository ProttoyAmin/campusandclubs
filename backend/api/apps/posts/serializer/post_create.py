from apps.media.constants import MAX_MEDIA_SIZE
from django.core.files.uploadedfile import UploadedFile
from core.policies.utils import current_user
from rest_framework import serializers

from apps.posts.dtos.createpostdto import PostCreateAttrs
from apps.posts.models import ReplyPolicy, ShareChannel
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


class _MediaInput(serializers.Serializer):
    content = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    # New files to upload, in display order.
    media = MultiFileField(required=False, allow_empty=True, max_length=MAX_FILES_PER_POST)
    # The author's earlier uploads to show again, without uploading twice.
    media_ids = serializers.ListField(
        child=serializers.CharField(), required=False, allow_empty=True, max_length=MAX_FILES_PER_POST)

    def _check_media(self, attrs):
        media: list[UploadedFile] = attrs.get('media') or []
        media_ids: list[str] = attrs.get('media_ids') or []
        if len(media) + len(media_ids) > MAX_FILES_PER_POST:
            raise serializers.ValidationError({"media": [f"A post can have at most {MAX_FILES_PER_POST} files."]})
        for file in media:
            if file.size and file.size > MAX_MEDIA_SIZE:
                raise serializers.ValidationError(
                    {"media": [f"{file.name} is too large. Maximum size is {MAX_MEDIA_SIZE // (1024 * 1024)}MB"]})
        return media, media_ids


class PostCreateSerializer(_MediaInput):
    clubs = serializers.PrimaryKeyRelatedField(
        queryset=Club.objects.all(), required=False, allow_null=True, many=True)
    reply_policy = serializers.ChoiceField(choices=ReplyPolicy.choices, required=False)
    # Optional unit of the club (with exactly one club).
    unit = serializers.IntegerField(required=False, allow_null=True)

    def __init__(self, *args, **kwargs):
        from apps.clubs.repositories import ClubRepository
        super().__init__(*args, **kwargs)
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            # A real queryset: ClubService.list_clubs() returns a cached
            # *list* on a cache hit, which a PrimaryKeyRelatedField can't .get() from.
            self.fields['clubs'].child_relation.queryset = ClubRepository().joined_by(current_user(request))

    def validate(self, attrs) -> PostCreateAttrs:
        media, media_ids = self._check_media(attrs)
        if not attrs.get('content') and not media and not media_ids:
            raise serializers.ValidationError("Content or Media is required")
        return PostCreateAttrs(
            content=attrs.get('content'), media=media, media_ids=media_ids,
            clubs=attrs.get('clubs'), reply_policy=attrs.get('reply_policy'),
            unit=attrs.get('unit'),
        )


class ReplyCreateSerializer(_MediaInput):
    """POST /posts/<id>/replies/"""

    def validate(self, attrs):
        media, media_ids = self._check_media(attrs)
        if not (attrs.get('content') or "").strip() and not media and not media_ids:
            raise serializers.ValidationError({"content": ["Write something or attach media."]})
        return {"content": attrs.get("content") or "", "files": media, "media_ids": media_ids}


class QuoteCreateSerializer(_MediaInput):
    """POST /posts/<id>/quote/ ; `club` posts the quote in one of your clubs."""
    club = serializers.PrimaryKeyRelatedField(queryset=Club.objects.all(), required=False, allow_null=True)

    def validate(self, attrs):
        media, media_ids = self._check_media(attrs)
        if not (attrs.get('content') or "").strip():
            raise serializers.ValidationError({"content": ["Say something about the post you're quoting."]})
        return {"content": attrs["content"], "club": attrs.get("club"), "files": media, "media_ids": media_ids}


class PostUpdateSerializer(serializers.Serializer):
    """PATCH /posts/<id>/ : text and who can reply. Edits show an "edited" mark."""
    content = serializers.CharField(required=False, allow_blank=True)
    reply_policy = serializers.ChoiceField(choices=ReplyPolicy.choices, required=False)


class ShareCreateSerializer(serializers.Serializer):
    """POST /posts/<id>/share/ : {channel: "chat", chat_ids, message} or {channel: "link"}."""
    channel = serializers.ChoiceField(choices=ShareChannel.choices, default=ShareChannel.CHAT)
    chat_ids = serializers.ListField(child=serializers.UUIDField(), required=False, allow_empty=True, max_length=20)
    message = serializers.CharField(required=False, allow_blank=True, default="", max_length=4000)


class LikeStateSerializer(serializers.Serializer):
    is_liked = serializers.BooleanField()
    like_count = serializers.IntegerField()


class RepostStateSerializer(serializers.Serializer):
    is_reposted = serializers.BooleanField()
    repost_count = serializers.IntegerField()


class ShareResultSerializer(serializers.Serializer):
    share_count = serializers.IntegerField()
    message_ids = serializers.ListField(child=serializers.CharField())
