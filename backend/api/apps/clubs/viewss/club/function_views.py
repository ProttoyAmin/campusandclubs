"""
Club function views: discovery, posts, stats and the permission catalogue.

Views here only read input, call one service method and serialize. Every
"may this user do X" check happens inside the service (ClubPolicy), which
raises DRF errors that the API exception handler turns into responses.
"""
from datetime import timedelta

from django.utils import timezone
from core.policies.public_access import PublicRead
from rest_framework import permissions, response, serializers, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.request import Request

from core import pagination
from apps.clubs.models import ClubPermission
from apps.clubs.modules import enabled_modules
from apps.clubs.permission_registry import grouped as permission_groups
from apps.clubs.serializer.club.club import ClubSerializer
from apps.clubs.services.club.club_service import ClubService

__all__ = [
    "ClubPermissionsSerializer",
    "list_permissions",
    "get_club_permissions",
    "list_posts",
    "recommended_clubs",
    "trending_clubs",
    "search_clubs",
    "clubs_by_origin",
    "club_stats",
]


class ClubPermissionsSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClubPermission
        fields = "__all__"


# ---------------------------------------------------------------------------
# Permission catalogue
# ---------------------------------------------------------------------------

@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def list_permissions(request: Request) -> response.Response:
    """GET /clubs/permissions/ -> every permission codename (not club-specific)."""
    return response.Response(
        ClubPermissionsSerializer(ClubPermission.objects.all(), many=True, context={"request": request}).data,
        status=status.HTTP_200_OK,
    )


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def get_club_permissions(request: Request, pk: str) -> response.Response:
    """GET /clubs/<pk>/permissions/ -> the role editor's permission list.

    Only for members holding a Governance permission (checked in the service).
    """
    service = ClubService.from_request(request)
    club = service.get_club(pk)
    club_permissions = service.club_permissions(club)

    return response.Response({
        "club_id": str(club.id),
        "club_name": club.name,
        "total_permissions": club_permissions.count(),
        "permissions": [p.codename for p in club_permissions],
        "details": [
            {"id": p.id, "codename": p.codename, "name": p.name, "weight": p.weight}
            for p in club_permissions
        ],
        # Tier -> permissions, with descriptions, what each implies, where it
        # can be granted (scopes) and its module. Modules that are off are left out.
        "groups": permission_groups(modules=enabled_modules(club)),
    })


# ---------------------------------------------------------------------------
# Posts
# ---------------------------------------------------------------------------

@api_view(["GET"])
@permission_classes([PublicRead])
def list_posts(request: Request, pk: str) -> response.Response:
    """GET /clubs/<pk>/posts/?media=True&unit=<id> -> posts for anyone who can view the club."""
    from apps.posts.serializer.post_serializers import PostSerializer

    service = ClubService.from_request(request)
    club = service.get_club(pk)
    unit = request.query_params.get("unit")
    posts = service.list_posts(club, media_only=request.query_params.get("media", "False") == "True",
                               unit_id=int(unit) if unit and unit.isdigit() else None)

    paginator = pagination.StandardResultsSetPagination()
    page = paginator.paginate_queryset(posts, request)
    serializer = PostSerializer(page, many=True, context={"request": request})
    return paginator.get_paginated_response(serializer.data)


# ---------------------------------------------------------------------------
# Discovery
# ---------------------------------------------------------------------------

@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def recommended_clubs(request: Request) -> response.Response:
    """Recommended clubs for the signed-in user (see ClubRepository.recommend_for_user)."""
    service = ClubService.from_request(request)
    user = service.require_actor()
    clubs = service.recommend_for_user(user)

    serializer = ClubSerializer(clubs, many=True, context={"request": request})
    return response.Response({
        "user_id": user.id,
        "username": user.username,
        "recommendation_basis": "engagement_and_popularity",
        "total_recommendations": clubs.count(),
        "clubs": serializer.data,
    })


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def trending_clubs(request: Request) -> response.Response:
    """Most active/popular clubs in the last 7 days."""
    clubs = ClubService.from_request(request).trending_clubs()

    serializer = ClubSerializer(clubs, many=True, context={"request": request})
    return response.Response({
        "period": "last_7_days",
        "total_trending": clubs.count(),
        "clubs": serializer.data,
    })


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def search_clubs(request: Request) -> response.Response:
    """Search clubs by name, origin, about, or slug (?q=, at least 2 characters)."""
    query = request.query_params.get("q", "")
    if not query or len(query.strip()) < 2:
        return response.Response(
            {"detail": "Search query must be at least 2 characters."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    clubs = ClubService.from_request(request).search_clubs(query.strip())

    paginator = pagination.StandardResultsSetPagination()
    page = paginator.paginate_queryset(clubs, request)
    serializer = ClubSerializer(page, many=True, context={"request": request})
    return paginator.get_paginated_response({
        "query": query,
        "total_results": clubs.count(),
        "results": serializer.data,
    })


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def clubs_by_origin(request: Request, origin: str) -> response.Response:
    """All public clubs from a specific origin."""
    clubs = ClubService.from_request(request).clubs_by_origin(origin)

    paginator = pagination.StandardResultsSetPagination()
    page = paginator.paginate_queryset(clubs, request)
    serializer = ClubSerializer(page, many=True, context={"request": request})
    return paginator.get_paginated_response({
        "origin": origin,
        "total_clubs": clubs.count(),
        "clubs": serializer.data,
    })


# ---------------------------------------------------------------------------
# Stats
# ---------------------------------------------------------------------------

@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def club_stats(request: Request, pk: str) -> response.Response:
    """GET /clubs/<pk>/stats/ -> statistics for anyone who can view the club."""
    service = ClubService.from_request(request)
    club = service.get_club(pk)
    stats = service.get_club_stats(club, since=timezone.now() - timedelta(days=30))
    policy = service.policy_for(club)
    membership = policy.membership

    return response.Response({
        "club_id": str(club.id),
        "club_name": club.name,
        "overview": {
            "total_members": stats["member_count"],
            "total_posts": stats["post_count"],
            "total_events": stats["event_count"],
            "created_at": club.created_at,
            "privacy": club.privacy,
        },
        "recent_activity": {
            "posts_last_30_days": stats["recent_posts"],
            "events_last_30_days": stats["recent_events"],
            "new_members_last_30_days": stats["new_members"],
            "engagement_rate": stats["engagement_rate"],
        },
        "role_distribution": stats["roles_data"],
        "membership_info": {
            "is_member": policy.is_member,
            "is_owner": policy.is_owner,
            "joined_at": membership.joined_at if membership else None,
        },
    })
