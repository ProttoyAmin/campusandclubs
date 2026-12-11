"""Looking up other users. Visibility is the service's job (UserPolicy)."""
from rest_framework import permissions
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.mixins import ServiceMixin
from core.pagination import StandardResultsSetPagination
from core.policies.public_access import PublicRead

from ...schema.discovery import (
    list_users_schema,
    retrieve_user_by_username_schema,
    search_users_schema,
    user_clubs_schema,
    user_posts_schema,
)
from ...serializers.user import PrivateUserSerializer, UserMinimalSerializer, UserProfileSerializer
from ...services import UserService


class _UserView(ServiceMixin[UserService], APIView):
    service_class = UserService

    def paginate(self, request: Request, queryset, serializer_class) -> Response:
        paginator = StandardResultsSetPagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        data = serializer_class(page, many=True, context={"request": request}).data
        return paginator.get_paginated_response(data)


class UserDetailView(_UserView):
    """A profile in full, or its private preview (with `detail`)."""
    permission_classes = [PublicRead]

    @retrieve_user_by_username_schema
    def get(self, request: Request, username: str) -> Response:
        profile = self.get_service().get_profile(username)
        context = {"request": request}
        if profile.full:
            return Response(UserProfileSerializer(profile.user, context=context).data)
        return Response({"detail": profile.reason or "This profile is private.",
                         **PrivateUserSerializer(profile.user, context=context).data})


class UserListView(_UserView):
    permission_classes = [permissions.IsAuthenticated]

    @list_users_schema
    def get(self, request: Request) -> Response:
        return self.paginate(request, self.get_service().list_users(), UserMinimalSerializer)


class UserSearchView(_UserView):
    permission_classes = [permissions.IsAuthenticated]

    @search_users_schema
    def get(self, request: Request) -> Response:
        users = self.get_service().search(request.query_params.get("q", ""))
        return self.paginate(request, users, UserMinimalSerializer)


class UserPostsView(_UserView):
    """A user's own posts. ?media=true|false filters by attached media."""
    permission_classes = [PublicRead]

    @user_posts_schema
    def get(self, request: Request, user_id) -> Response:
        from apps.posts.serializer import PostSerializer

        posts = self.get_service().posts_of(user_id, request.query_params.get("media"))
        return self.paginate(request, posts, PostSerializer)


class UserClubsView(_UserView):
    """Active clubs a user is a member of."""
    permission_classes = [permissions.IsAuthenticated]

    @user_clubs_schema
    def get(self, request: Request, username: str) -> Response:
        from apps.clubs.serializer.club.club import ClubListSerializer

        user, clubs = self.get_service().clubs_of(username)
        return Response({
            "user_id": user.id,
            "username": user.username,
            "club_count": clubs.count(),
            "clubs": ClubListSerializer(clubs, many=True, context={"request": request}).data,
        })
