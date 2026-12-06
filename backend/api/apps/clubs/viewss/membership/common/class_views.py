from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.clubs.models import Club
from apps.clubs.policies.club import ClubPolicy
from apps.clubs.serializer.membership.member_detail import MemberDetailSerializer
from apps.clubs.services.membership.membership_service import MembershipService
from core.mixins import PolicyMixin, ServiceMixin
from core.response.api_response import ApiResponse

__all__ = ["MemberDetailAPIView"]


class MemberDetailAPIView(
    ServiceMixin[MembershipService], PolicyMixin[ClubPolicy, Club], APIView
):
    """GET /clubs/<pk>/members/<username>/ -> one member's details, by username."""

    service_class = MembershipService
    policy_class = ClubPolicy
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request: Request, pk: str, username: str) -> Response:
        club = get_object_or_404(Club, pk=pk, deleted_at__isnull=True)

        decision = self.get_policy(request, club).can_view_member()
        if not decision.allowed:
            return Response({"detail": decision.reason}, status=status.HTTP_403_FORBIDDEN)

        membership = self.get_service(request).get_member_detail(club, username)
        serializer = MemberDetailSerializer(membership, context={"request": request})
        return ApiResponse(serializer.data)
