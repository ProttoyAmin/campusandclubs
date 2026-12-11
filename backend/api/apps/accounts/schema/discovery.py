"""OpenAPI docs for looking up other users (accounts/users/..., all/, search/)."""
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, PolymorphicProxySerializer, extend_schema, inline_serializer
from rest_framework import serializers

from ..serializers.user import PrivateUserSerializer, UserMinimalSerializer, UserProfileSerializer

USERS = "Users"


class PrivateProfilePreviewSerializer(PrivateUserSerializer):
    """What a viewer gets for a profile they may not see in full."""
    detail = serializers.CharField(help_text="Why the profile is hidden.")

    class Meta(PrivateUserSerializer.Meta):
        fields = ["detail", *PrivateUserSerializer.Meta.fields]
        read_only_fields = fields


def _paginated(inner, name: str):
    return inline_serializer(name=name, fields={
        "count": serializers.IntegerField(),
        "next": serializers.URLField(allow_null=True),
        "previous": serializers.URLField(allow_null=True),
        "results": inner,
    })


PAGE = OpenApiParameter("page", OpenApiTypes.INT, OpenApiParameter.QUERY, required=False)
PAGE_SIZE = OpenApiParameter("page_size", OpenApiTypes.INT, OpenApiParameter.QUERY, required=False)
PaginatedUsers = _paginated(UserMinimalSerializer(many=True), "PaginatedUserMinimalList")

list_users_schema = extend_schema(
    operation_id="list_users",
    summary="List users",
    description="Users the viewer may discover (not hidden from search, not blocked).",
    tags=[USERS], parameters=[PAGE, PAGE_SIZE],
    responses={200: PaginatedUsers},
)

search_users_schema = extend_schema(
    operation_id="search_users",
    summary="Search users",
    description="By username or name (never by email). At least 2 characters.",
    tags=[USERS],
    parameters=[OpenApiParameter("q", OpenApiTypes.STR, OpenApiParameter.QUERY, required=True), PAGE, PAGE_SIZE],
    responses={200: PaginatedUsers},
)

retrieve_user_by_username_schema = extend_schema(
    operation_id="get_user_by_username",
    summary="Get a user's profile",
    tags=[USERS],
    responses={
        200: PolymorphicProxySerializer(
            component_name="UserDetail",
            serializers=[UserProfileSerializer, PrivateProfilePreviewSerializer],
            resource_type_field_name=None,
        ),
        404: OpenApiResponse(description="User not found."),
    },
)


def user_posts_schema(view_method):
    """Built lazily: the posts serializer imports accounts."""
    from apps.posts.serializer import PostSerializer

    return extend_schema(
        operation_id="list_user_posts",
        summary="A user's posts",
        tags=[USERS],
        parameters=[OpenApiParameter("media", OpenApiTypes.BOOL, OpenApiParameter.QUERY, required=False,
                                     description="true: only posts with media; false: only without."),
                    PAGE, PAGE_SIZE],
        responses={200: _paginated(PostSerializer(many=True), "PaginatedUserPostList")},
    )(view_method)


def user_clubs_schema(view_method):
    """Built lazily: the clubs serializer imports accounts."""
    from apps.clubs.serializer.club.club import ClubListSerializer

    return extend_schema(
        operation_id="list_user_clubs",
        summary="A user's clubs",
        tags=[USERS],
        responses={200: inline_serializer(name="UserClubs", fields={
            "user_id": serializers.UUIDField(),
            "username": serializers.CharField(),
            "club_count": serializers.IntegerField(),
            "clubs": ClubListSerializer(many=True),
        })},
    )(view_method)
