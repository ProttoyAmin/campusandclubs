"""
Membership function views: member lists, search and details by user id.

Views only read input, call the service and serialize. Who may see what is
decided by ClubPolicy inside the services.
"""
from rest_framework import permissions, response, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.request import Request

from core import pagination
from apps.clubs.permission_registry import PermissionCodename
from apps.clubs.serializer.membership.m_serializers import MemberListSerializer, MembershipSerializer
from apps.clubs.services.club.club_service import ClubService
from apps.clubs.services.membership.membership_service import MembershipService

__all__ = ["list_members", "search_members", "member_detail"]


def _moderation_context(club, memberships) -> dict:
    """Running timeouts and pending leave requests for one page of members."""
    from django.utils import timezone
    from apps.clubs.models import LeaveApplication, MemberSanction
    from apps.clubs.models.enums import LeaveApplicationStatus, SanctionType

    user_ids = [m.user_id for m in memberships]
    timeouts: dict = {}
    for user_id, expires_at in (
        MemberSanction.objects.filter(
            club=club, user_id__in=user_ids, type=SanctionType.TIMEOUT,
            revoked_at__isnull=True, expires_at__gt=timezone.now(),
        ).order_by("expires_at").values_list("user_id", "expires_at")
    ):
        timeouts[user_id] = expires_at  # latest wins
    leave_requests = dict(
        LeaveApplication.objects.filter(
            club=club, membership_id__in=[m.pk for m in memberships],
            status=LeaveApplicationStatus.PENDING,
        ).values_list("membership_id", "id")
    )
    return {"timeouts": timeouts, "leave_requests": leave_requests}


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def list_members(request: Request, pk: str) -> response.Response:
    """GET /clubs/<pk>/members/ -> members, for anyone who can view the club.

    Query params:
    - role: filter by role name
    - search: username / email / first / last name
    - sort: joined_at (default), username, role
    - order: asc / desc (default)
    """
    service = ClubService.from_request(request)
    club = service.get_club(pk)
    memberships = service.list_members(
        club,
        role_name=request.query_params.get("role"),
        search=request.query_params.get("search"),
        sort_by=request.query_params.get("sort", "joined_at"),
        order=request.query_params.get("order", "desc"),
    )
    policy = service.policy_for(club)

    paginator = pagination.StandardResultsSetPagination()
    page = paginator.paginate_queryset(memberships, request)
    serializer = MemberListSerializer(page, many=True, context={
        "request": request,
        **_moderation_context(club, page or []),
    })

    return paginator.get_paginated_response({
        "club_id": str(club.id),
        "club_name": club.name,
        "total_members": memberships.count(),
        "is_member": policy.is_member,
        "is_owner": policy.is_owner,
        "members": serializer.data,
    })


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def search_members(request: Request, pk: str) -> response.Response:
    """GET /clubs/<pk>/members/search/?q= -> members-only search."""
    query = request.query_params.get("q", "")
    if not query:
        return response.Response({"detail": "Empty query."}, status=status.HTTP_400_BAD_REQUEST)

    service = ClubService.from_request(request)
    club = service.get_club(pk)
    memberships = service.search_members(club, query)

    return response.Response({
        "club_id": club.id,
        "club_name": club.name,
        "query": query,
        "total_results": memberships.count(),
        "members": MembershipSerializer(memberships, many=True, context={"request": request}).data,
    })


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def member_detail(request: Request, pk: str, user_id: str) -> response.Response:
    """GET /clubs/<pk>/members/<user_id>/ -> one member by user id (members only).

    The username route (MemberDetailAPIView) is the full member page; this one
    is the short summary.
    """
    from apps.posts.models import Post

    club = ClubService.from_request(request).get_club(pk)
    membership = MembershipService.from_request(request).get_member_by_user_id(club, user_id)

    post_count = Post.objects.filter(author_id=user_id, club=club, deleted_at__isnull=True).count()

    return response.Response({
        "club": {"id": str(club.id), "name": club.name, "slug": club.slug},
        "member": MembershipSerializer(membership).data,
        "post_count": post_count,
        "roles": [
            {"id": str(role.id), "name": role.name, "color": role.color}
            for role in membership.roles.all()
        ],
        "permissions": membership.user_permissions(),
        "is_owner": str(club.owner_id) == str(user_id),
        "can_manage": membership.has_permission(PermissionCodename.CLUB_ADMIN),
    })
