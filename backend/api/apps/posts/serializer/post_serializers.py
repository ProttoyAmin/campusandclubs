"""
Post cards. A page is serialized with a fixed number of queries: the
list serializer looks up the viewer's likes, reposts and the authors' club
roles for the whole page once (see PostListSerializer), and counts come
from PostStats. Load posts through PostRepository.cards().
"""
from __future__ import annotations

from typing import Any

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.accounts.serializers.user.profile import UserMinimalSerializer
from apps.media.serializers import MediaListSerializer
from apps.posts.models import Post, PostKind


def _username_or_none(user):
    """None for a disabled or deleted author (shown as "Unavailable account")."""
    from apps.accounts.serializers.user.unavailable import is_unavailable
    return None if is_unavailable(user) else user.username


def _viewer(context: dict[str, Any]):
    request = context.get("request")
    user = getattr(request, "user", None)
    return user if user is not None and user.is_authenticated else None


def prime(context: dict[str, Any], posts: list[Post]) -> None:
    """Viewer state for a page of posts, stored in the serializer context."""
    from apps.posts.repository import PostRepository

    posts = [p for p in posts if p is not None]
    if not posts:
        return
    nested = [p.repost_of for p in posts if p.repost_of_id and p.repost_of]
    everything = posts + nested
    repo = PostRepository()
    viewer = _viewer(context)
    ids = repo.target_ids(everything)
    context.setdefault("_liked", set()).update(repo.liked_ids(viewer, ids))
    context.setdefault("_reposted", set()).update(repo.reposted_ids(viewer, ids))
    context.setdefault("_roles", {}).update(repo.author_roles(everything))
    from apps.accounts.serializers.user.profile import prime_users
    quoted = [p.quote_of for p in everything if p.quote_of_id and p.quote_of]
    prime_users(context, [p.author for p in everything + quoted])
    context["_primed"] = True


class MediaTargetSerializer(serializers.Serializer):
    id = serializers.CharField()
    model = serializers.CharField()


class ClubRoleBadgeSerializer(serializers.Serializer):
    name = serializers.CharField()
    color = serializers.CharField(allow_null=True)


class OriginalPostDataSerializer(serializers.Serializer):
    id = serializers.CharField()
    author_username = serializers.CharField(allow_null=True)
    content = serializers.CharField()
    created_at = serializers.DateTimeField()


def _club_schema():
    from apps.clubs.serializer.club.club import ClubMinimalSerializer
    return ClubMinimalSerializer(allow_null=True)


class PostMediaSerializer(MediaListSerializer):
    """Media on a post card; `target` without loading the post again."""

    @extend_schema_field(MediaTargetSerializer)
    def get_target(self, obj):
        return {"id": obj.object_id, "model": "Post"}


class PostEmbedSerializer(serializers.ModelSerializer):
    """A quoted post inside a card, or a post shared into a chat."""
    id = serializers.CharField()
    author = serializers.SerializerMethodField()
    club = serializers.SerializerMethodField()
    media = PostMediaSerializer(many=True, read_only=True)
    unavailable = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = ["id", "kind", "author", "club", "content", "media", "is_edited", "created_at", "unavailable"]

    @extend_schema_field(UserMinimalSerializer)
    def get_author(self, obj: Post):
        return _author_data(obj, self.context)

    @extend_schema_field(_club_schema())
    def get_club(self, obj: Post):
        return _club_data(obj, self.context)

    def get_unavailable(self, obj: Post) -> bool:
        return False


class UnavailablePostSerializer(serializers.Serializer):
    """What a reader gets for a post they can't see or that was deleted."""
    id = serializers.CharField()
    unavailable = serializers.BooleanField()


def _author_data(post: Post, context: dict[str, Any]):
    """The author as UserMinimalSerializer, once per author per response."""
    from apps.accounts.serializers.user.unavailable import serialize_user
    cache = context.setdefault("_authors", {})
    if post.author_id not in cache:
        cache[post.author_id] = serialize_user(UserMinimalSerializer, post.author, context)
    return cache[post.author_id]


def _club_data(post: Post, context: dict[str, Any]):
    if not post.club_id:
        return None
    cache = context.setdefault("_clubs", {})
    if post.club_id not in cache:
        from apps.clubs.serializer.club.club import ClubMinimalSerializer
        cache[post.club_id] = ClubMinimalSerializer(post.club, context=context).data
    return cache[post.club_id]


def _is_public(post: Post) -> bool:
    """Anyone may see it (no per-reader check needed)."""
    from apps.clubs.models import Visibility
    if post.club_id:
        return post.club.privacy == Visibility.PUBLIC
    return post.author is not None and not post.author.is_private and post.author.deactivated_at is None


def embed_or_unavailable(post: Post | None, context: dict[str, Any], *, check_access: bool = False):
    if post is None or post.is_deleted:
        return {"id": str(post.pk) if post else None, "unavailable": True}
    if check_access and not _is_public(post):
        # Private account or non-public club: check this reader (cached per post).
        from apps.posts.policies import PostPolicy
        cache = context.setdefault("_can_view", {})
        if post.pk not in cache:
            request = context.get("request")
            cache[post.pk] = PostPolicy(getattr(request, "user", None), post).can_view().allowed
        if not cache[post.pk]:
            return {"id": str(post.pk), "unavailable": True}
    return PostEmbedSerializer(post, context=context).data


class PostListSerializer(serializers.ListSerializer):
    def to_representation(self, data):
        items = list(data.all() if hasattr(data, "all") else data)
        prime(self.child.context, items)
        return [self.child.to_representation(item) for item in items]


class PostStatsMixin(serializers.Serializer):
    like_count = serializers.SerializerMethodField()
    reply_count = serializers.SerializerMethodField()
    quote_count = serializers.SerializerMethodField()
    repost_count = serializers.SerializerMethodField()
    share_count = serializers.SerializerMethodField()
    view_count = serializers.SerializerMethodField()
    # Old name for reply_count (frontend still reads it).
    comment_count = serializers.SerializerMethodField()

    @staticmethod
    def _stat(obj: Post, name: str) -> int:
        from apps.posts.models import PostStats
        try:
            return getattr(obj.stats, name) or 0
        except PostStats.DoesNotExist:
            return 0

    def get_like_count(self, obj) -> int: return self._stat(obj, "like_count")
    def get_reply_count(self, obj) -> int: return self._stat(obj, "reply_count")
    def get_comment_count(self, obj) -> int: return self._stat(obj, "reply_count")
    def get_quote_count(self, obj) -> int: return self._stat(obj, "quote_count")
    def get_repost_count(self, obj) -> int: return self._stat(obj, "repost_count")
    def get_share_count(self, obj) -> int: return self._stat(obj, "share_count")
    def get_view_count(self, obj) -> int: return self._stat(obj, "view_count")


class PostSerializer(PostStatsMixin, serializers.ModelSerializer):
    """A post card (post, reply, quote or repost)."""
    id = serializers.CharField()
    author = serializers.SerializerMethodField()
    author_url = serializers.SerializerMethodField()

    club = serializers.SerializerMethodField()
    club_url = serializers.SerializerMethodField()
    club_roles = serializers.SerializerMethodField()
    #: {id, name, color} of the club unit the post is filed under, or null
    unit = serializers.SerializerMethodField()

    media = PostMediaSerializer(many=True, read_only=True)

    reply_to = serializers.CharField(source="reply_to_id", allow_null=True, read_only=True)
    root = serializers.CharField(source="root_id", allow_null=True, read_only=True)
    reply_to_username = serializers.SerializerMethodField()
    quote_of = serializers.SerializerMethodField()
    repost_of = serializers.SerializerMethodField()

    # Viewer state (about the post the buttons act on: the original, for a repost)
    is_liked = serializers.SerializerMethodField()
    is_reposted = serializers.SerializerMethodField()
    is_shared = serializers.SerializerMethodField()
    can_edit = serializers.SerializerMethodField()
    can_remove = serializers.SerializerMethodField()
    removal_needs_reason = serializers.SerializerMethodField()
    is_deleted = serializers.BooleanField(read_only=True)

    # Old fields kept until the frontend moves to quote_of / repost_of.
    original_post = serializers.SerializerMethodField()
    original_post_data = serializers.SerializerMethodField()

    url = serializers.SerializerMethodField()

    class Meta:
        model = Post
        list_serializer_class = PostListSerializer
        fields = [
            'id', 'url', 'kind',
            'author', 'author_url',
            'club', 'club_url', 'club_roles', 'unit',
            'content', 'media', 'is_pinned', 'reply_policy',
            'reply_to', 'root', 'depth', 'reply_to_username',
            'quote_of', 'repost_of',
            'original_post', 'original_post_data',
            'like_count', 'reply_count', 'comment_count', 'quote_count',
            'repost_count', 'share_count', 'view_count',
            'is_liked', 'is_reposted', 'is_shared',
            'can_edit', 'can_remove', 'removal_needs_reason',
            'is_public', 'is_edited', 'edited_at', 'is_deleted', 'created_at', 'updated_at',
        ]
        read_only_fields = fields

    # ---- tombstones ----------------------------------------------------

    def to_representation(self, instance: Post):
        if not self.context.get("_primed"):
            prime(self.context, [instance])
        data = super().to_representation(instance)
        if instance.is_deleted:
            # Keep the thread shape; drop what was said and by whom.
            from apps.accounts.serializers.user.unavailable import placeholder_for
            data.update(content="", media=[], quote_of=None, original_post_data=None,
                        author=placeholder_for(UserMinimalSerializer().fields.keys()),
                        author_url=None, can_edit=False, can_remove=False)
        return data

    # ---- people and clubs --------------------------------------------

    @extend_schema_field(UserMinimalSerializer)
    def get_author(self, obj: Post):
        return _author_data(obj, self.context)

    def get_author_url(self, obj) -> str | None:
        from apps.accounts.serializers.user.unavailable import is_unavailable
        request = self.context.get('request')
        if request and not is_unavailable(obj.author):
            return request.build_absolute_uri(f'/api/v1/accounts/auth/users/{obj.author.id}/')
        return None

    @extend_schema_field(_club_schema())
    def get_club(self, obj: Post):
        return _club_data(obj, self.context)

    def get_unit(self, obj: Post) -> dict | None:
        unit = obj.unit if obj.unit_id else None
        if unit is None or unit.archived_at is not None:
            return None
        return {"id": unit.pk, "name": unit.name, "color": unit.color}

    def get_club_url(self, obj) -> str | None:
        request = self.context.get('request')
        if obj.club_id and request:
            return request.build_absolute_uri(f'/api/v1/clubs/{obj.club_id}/')
        return None

    @extend_schema_field(ClubRoleBadgeSerializer(many=True, allow_null=True))
    def get_club_roles(self, obj: Post):
        if not obj.club_id or obj.author_id is None:
            return None
        return self.context.get("_roles", {}).get((obj.club_id, obj.author_id))

    def get_reply_to_username(self, obj: Post) -> str | None:
        if obj.kind != PostKind.REPLY or not obj.reply_to_id or obj.reply_to is None:
            return None
        return _username_or_none(obj.reply_to.author)

    # ---- quote / repost ----------------------------------------------

    @extend_schema_field(PostEmbedSerializer(allow_null=True))
    def get_quote_of(self, obj: Post):
        if not obj.quote_of_id:
            # A quote whose post was hard-deleted still says so.
            return {"id": None, "unavailable": True} if obj.kind == PostKind.QUOTE else None
        return embed_or_unavailable(obj.quote_of, self.context, check_access=True)

    def get_repost_of(self, obj: Post):
        """The full card of the re-shared post (it can't be a repost itself)."""
        if not obj.repost_of_id or obj.repost_of is None:
            return None
        return PostSerializer(obj.repost_of, context=self.context).data

    def get_original_post(self, obj: Post) -> str | None:
        target = obj.repost_of_id or obj.quote_of_id
        return str(target) if target else None

    @extend_schema_field(OriginalPostDataSerializer(allow_null=True))
    def get_original_post_data(self, obj: Post):
        original = obj.repost_of if obj.repost_of_id else obj.quote_of if obj.quote_of_id else None
        if original is None or original.is_deleted:
            return None
        return {
            'id': str(original.id),
            'author_username': _username_or_none(original.author),
            'content': original.content,
            'created_at': original.created_at,
        }

    # ---- viewer state --------------------------------------------------

    def _target_id(self, obj: Post) -> str:
        return str(obj.repost_of_id or obj.pk)

    def get_is_liked(self, obj: Post) -> bool:
        return self._target_id(obj) in self.context.get("_liked", set())

    def get_is_reposted(self, obj: Post) -> bool:
        return self._target_id(obj) in self.context.get("_reposted", set())

    def get_is_shared(self, obj: Post) -> bool:
        return False

    def get_can_edit(self, obj: Post) -> bool:
        viewer = _viewer(self.context)
        return bool(viewer and obj.author_id == viewer.pk and obj.kind != PostKind.REPOST)

    def _can_moderate(self, obj: Post) -> bool:
        """posts.manage + outranks the author, cached per club for this response."""
        viewer = _viewer(self.context)
        if viewer is None or not obj.club_id:
            return False
        from apps.clubs.policies.club import ClubPolicy
        cache = self.context.setdefault('_club_policies', {})
        policy = cache.get(obj.club_id)
        if policy is None:
            policy = cache[obj.club_id] = ClubPolicy(viewer, obj.club)
        if not policy.has_permission('posts.manage') and not obj.unit_id:
            return False  # quick no; unit posts may still be managed by the unit's lead
        return policy.can_moderate_post(obj).allowed

    def get_can_remove(self, obj: Post) -> bool:
        viewer = _viewer(self.context)
        if viewer is None:
            return False
        return obj.author_id == viewer.pk or self._can_moderate(obj)

    def get_removal_needs_reason(self, obj: Post) -> bool:
        viewer = _viewer(self.context)
        return bool(viewer and obj.author_id != viewer.pk and self._can_moderate(obj))

    def get_url(self, obj) -> str | None:
        request = self.context.get('request')
        return request.build_absolute_uri(f'/api/v1/posts/{obj.id}/') if request else None


# The reposted card is a Post itself (recursive component in the schema).
PostSerializer.get_repost_of = extend_schema_field(PostSerializer(allow_null=True))(PostSerializer.get_repost_of)


class PostMinimalSerializer(serializers.ModelSerializer):
    id = serializers.CharField()
    media = PostMediaSerializer(many=True, read_only=True)

    class Meta:
        model = Post
        fields = ['id', 'kind', 'content', 'media']


class ThreadReplySerializer(PostSerializer):
    """A direct reply with its first replies inline."""
    children = serializers.SerializerMethodField()

    class Meta(PostSerializer.Meta):
        fields = PostSerializer.Meta.fields + ['children']
        read_only_fields = fields

    @extend_schema_field(PostSerializer(many=True))
    def get_children(self, obj) -> list:
        children = self.context.get("_children", {}).get(obj.pk, [])
        return PostSerializer(children, many=True, context=self.context).data
