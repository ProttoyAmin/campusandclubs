"""OpenAPI envelopes for the posts endpoints (names are global)."""
from rest_framework import serializers

from apps.accounts.serializers.user.profile import UserMinimalSerializer

from apps.posts.serializer import PostSerializer, ThreadReplySerializer
from apps.posts.serializer.post_create import (
    LikeStateSerializer,
    RepostStateSerializer,
    ShareResultSerializer,
)
from core.schema.api_response import api_response


class PostPageSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    next = serializers.CharField(allow_null=True)
    previous = serializers.CharField(allow_null=True)
    results = PostSerializer(many=True)


class TrendingPostsSerializer(serializers.Serializer):
    trending_posts = PostSerializer(many=True)
    time_range = serializers.CharField()


class PostLikerSerializer(serializers.Serializer):
    id = serializers.CharField()
    username = serializers.CharField()
    avatar = serializers.CharField(allow_null=True)


class PostLikersSerializer(serializers.Serializer):
    post_id = serializers.CharField()
    like_count = serializers.IntegerField()
    likes = PostLikerSerializer(many=True)


class PostPeoplePageSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    next = serializers.CharField(allow_null=True)
    previous = serializers.CharField(allow_null=True)
    results = UserMinimalSerializer(many=True)


class ThreadReplyPageSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    next = serializers.CharField(allow_null=True)
    previous = serializers.CharField(allow_null=True)
    results = ThreadReplySerializer(many=True)


class ThreadSerializer(serializers.Serializer):
    ancestors = PostSerializer(many=True)
    post = PostSerializer()
    replies = ThreadReplyPageSerializer()


class AnalyticsDaySerializer(serializers.Serializer):
    day = serializers.DateField()
    views = serializers.IntegerField()
    unique_viewers = serializers.IntegerField()


class PostAnalyticsSerializer(serializers.Serializer):
    views = serializers.IntegerField()
    unique_viewers = serializers.IntegerField()
    follower_views = serializers.IntegerField()
    non_follower_views = serializers.IntegerField()
    by_source = serializers.DictField(child=serializers.IntegerField())
    days = AnalyticsDaySerializer(many=True)
    likes = serializers.IntegerField()
    replies = serializers.IntegerField()
    quotes = serializers.IntegerField()
    reposts = serializers.IntegerField()
    shares = serializers.IntegerField()


PostItemResponse = api_response(PostSerializer(), name="PostItemResponse")
PostListResponse = api_response(PostSerializer(), name="PostListResponse", many=True)
PostPageResponse = api_response(PostPageSerializer(), name="PostPageResponse")
PostThreadResponse = api_response(ThreadSerializer(), name="PostThreadResponse")
PostLikeStateResponse = api_response(LikeStateSerializer(), name="PostLikeStateResponse")
PostRepostStateResponse = api_response(RepostStateSerializer(), name="PostRepostStateResponse")
PostShareResultResponse = api_response(ShareResultSerializer(), name="PostShareResultResponse")
PostAnalyticsResponse = api_response(PostAnalyticsSerializer(), name="PostAnalyticsResponse")

PostPeoplePageResponse = api_response(PostPeoplePageSerializer(), name="PostPeoplePageResponse")
