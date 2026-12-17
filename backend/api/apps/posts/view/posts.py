"""Posts CRUD. List/detail keep their old (unwrapped) shapes until the
frontend moves over; new endpoints answer the {success, message, data}
envelope."""
from __future__ import annotations

from typing import Any

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.request import Request
from rest_framework.response import Response

from apps.posts.serializer import PostCreateSerializer, PostSerializer, PostUpdateSerializer
from apps.posts.services import PostService
from apps.posts import schema as S
from apps.posts.throttles import PostWriteThrottle
from core.pagination import StandardResultsSetPagination
from core.response import ok
from core.policies.public_access import PublicReadOnly
from core.views import ServiceMixin


class PostListCreateView(ServiceMixin[PostService], generics.ListCreateAPIView):
    """GET: all visible top-level posts (?media=True/False). POST (multipart):
    content, clubs, media files, media_ids, reply_policy -> one post per club."""
    service_class = PostService
    pagination_class = StandardResultsSetPagination
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    permission_classes = [PublicReadOnly]
    throttle_classes = [PostWriteThrottle]

    def get_queryset(self):
        from apps.posts.models import PostKind
        service = self.get_service()
        qs = service.list_posts().exclude(kind__in=[PostKind.REPLY]).filter(
            club__isnull=True, author__is_private=False)
        media = self.request.query_params.get("media")
        if media == "True":
            qs = qs.filter(media__isnull=False).distinct()
        elif media == "False":
            qs = qs.filter(media__isnull=True)
        return service.repository.cards(qs)

    def get_serializer_class(self):
        return PostCreateSerializer if self.request.method == "POST" else PostSerializer

    @extend_schema(request=PostCreateSerializer, responses={201: S.PostListResponse})
    def create(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        service = self.get_service()
        posts = service.create_posts(
            content=data.get("content"),
            clubs=data.get("clubs") or [],
            files=data.get("media") or [],
            media_ids=data.get("media_ids") or [],
            reply_policy=data.get("reply_policy"),
            unit=data.get("unit"),
        )
        posts = list(service.repository.cards().filter(pk__in=[p.pk for p in posts]))
        return ok(PostSerializer(posts, many=True, context=self.get_serializer_context()).data,
                  "Post created successfully", status.HTTP_201_CREATED)


class PostDetailView(ServiceMixin[PostService], generics.GenericAPIView):
    """GET: the post as a thread: {ancestors, post, replies} (replies paged
    with ?page=, each with its first two replies inline). PATCH its text /
    reply policy (author). DELETE it (author, or a club moderator with
    {"reason": ...})."""
    service_class = PostService
    serializer_class = PostSerializer
    permission_classes = [PublicReadOnly]
    throttle_classes = [PostWriteThrottle]

    @extend_schema(operation_id="posts_detail", responses=S.PostThreadResponse, parameters=[
        OpenApiParameter("page", int), OpenApiParameter("page_size", int)])
    def get(self, request: Request, post_id):
        from apps.posts.view.thread import thread_payload
        return ok(thread_payload(request, post_id))

    @extend_schema(operation_id="posts_update", request=PostUpdateSerializer, responses=S.PostItemResponse)
    def patch(self, request: Request, post_id):
        service = self.get_service()
        post = service.get_visible(post_id)
        params = PostUpdateSerializer(data=request.data)
        params.is_valid(raise_exception=True)
        service.edit(post, **params.validated_data)
        post = service.repository.get_card(post.pk)
        return ok(PostSerializer(post, context={"request": request}).data, "Post updated.")

    @extend_schema(operation_id="posts_delete", parameters=[OpenApiParameter("reason", str)], responses={204: None})
    def delete(self, request: Request, post_id):
        service = self.get_service()
        post = service.get_visible(post_id)
        reason = request.data.get("reason") if hasattr(request.data, "get") else None
        service.soft_delete(post, reason=reason or request.query_params.get("reason"))
        return Response(status=status.HTTP_204_NO_CONTENT)
