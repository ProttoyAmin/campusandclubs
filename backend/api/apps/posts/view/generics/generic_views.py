from core.policies.public_access import PublicReadOnly
from rest_framework import status
from django.core.files.uploadedfile import UploadedFile
from typing import Any

from rest_framework.request import Request
from rest_framework.response import Response
from apps.posts.models.post import Post

from django.db.models import QuerySet
from rest_framework import generics

from apps.posts.models import Post
from apps.posts.serializer import PostSerializer, PostCreateSerializer
from apps.posts.services import PostService
from core.views import ServiceMixin
from core.pagination import StandardResultsSetPagination
from rest_framework.parsers import MultiPartParser, FormParser


class PostListCreateView(ServiceMixin[PostService], generics.ListCreateAPIView[Post]):
    service_class = PostService
    pagination_class = StandardResultsSetPagination
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self) -> QuerySet[Post]:
        return self.get_service(self.request).list_posts()

    def get_serializer_class(self, *args: Any, **kwargs: Any) -> type[PostCreateSerializer] | type[PostSerializer]:
        if (self.request.method == 'POST'):
            return PostCreateSerializer
        return PostSerializer

    def list(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        param = request.query_params.get('media')

        if param == "True":
            queryset = self.get_service(request).list_posts().filter(
                media__isnull=False
            )
            page = self.paginate_queryset(queryset)
            return self.get_paginated_response(PostSerializer(page, many=True).data)

        if param == "False":
            queryset = self.get_service(request).list_posts().filter(
                media__isnull=True
            )
            page = self.paginate_queryset(queryset)
            return self.get_paginated_response(PostSerializer(page, many=True).data)

        return super().list(request, *args, **kwargs)

    def create(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        """Multipart: content, clubs, media (one or more files), media_ids
        (the author's earlier uploads). See PostService.create_posts."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        posts = self.get_service(request).create_posts(
            content=data.get('content'),
            clubs=data.get('clubs') or [],
            files=data.get('media') or [],
            media_ids=data.get('media_ids') or [],
        )
        return Response(
            {"message": "Post created successfully",
             "data": PostSerializer(posts, many=True, context=self.get_serializer_context()).data},
            status=status.HTTP_201_CREATED,
        )


class PostUpdateDestroyView(ServiceMixin[PostService], generics.RetrieveUpdateDestroyAPIView[Post]):
    serializer_class = PostSerializer
    service_class = PostService
    lookup_field = 'id'
    lookup_url_kwarg = 'post_id'
    # Visitors can read a visible post (see core.policies.public_access).
    permission_classes = [PublicReadOnly]

    def retrieve(self, request, *args, **kwargs):  # type: ignore[override]
        post = self.get_object()
        self.get_service(request).ensure_can_view(post)
        return Response(self.get_serializer(post).data)

    def get_queryset(self) -> QuerySet[Post]:
        return self.get_service(self.request).list_posts()

    # type: ignore[override]
    def perform_destroy(self, instance: Post) -> None:
        # Authors delete freely; club moderators (posts.manage) must send {"reason": ...}
        self.get_service(self.request).soft_delete(
            instance, reason=self.request.data.get('reason') or self.request.query_params.get('reason'))
