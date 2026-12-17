"""Home feed and trending (moved from the old views.py; same response shapes)."""
from __future__ import annotations

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.posts.schema import PostPageSerializer, TrendingPostsSerializer
from apps.posts.serializer import PostSerializer
from apps.posts.services.feed_service import FeedService

from ._base import page_of


class FeedView(APIView):
    """GET /posts/feed/?search= : my posts, people I follow, public profiles,
    and my clubs. Replies are not in the feed."""
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="posts_feed", responses=PostPageSerializer, parameters=[
        OpenApiParameter("search", str), OpenApiParameter("page", int), OpenApiParameter("page_size", int)])
    def get(self, request: Request):
        qs = FeedService.from_request(request).home(search=request.query_params.get("search"))
        return Response(page_of(self, qs, PostSerializer))


class TrendingView(APIView):
    """GET /posts/trending/ : public posts from the last 24 hours by engagement."""
    permission_classes = [AllowAny]

    @extend_schema(operation_id="posts_trending", responses=TrendingPostsSerializer)
    def get(self, request: Request):
        posts = FeedService.from_request(request).trending()
        return Response({
            "trending_posts": PostSerializer(posts, many=True, context={"request": request}).data,
            "time_range": "24 hours",
        })
