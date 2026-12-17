"""
Membership class-based views: joining and leaving, member details,
membership applications and invites.

Thin views: validate input, call one service method, serialize. The
services check ClubPolicy and raise DRF errors (403/404/400), which the API
exception handler renders.
"""

from django.db.models import QuerySet
from django.urls import reverse
from rest_framework import generics, permissions, serializers, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.clubs.models.membership.leave_application import LeaveApplication
from core import pagination
from core.mixins import ServiceMixin
from core.response.api_response import ApiResponse
from apps.clubs.dtos.invite_dto import InviteAttrs
from apps.clubs.models import Invite, MembershipApplication
from apps.clubs.models.enums import InviteStatus
from apps.clubs.models.membership.form.enums import ApplicationStatus
from apps.clubs.serializer import ClubJoinSerializer, ClubMinimalSerializer, MembershipApplicationCreateSerializer
from apps.clubs.serializer.forms.form_serializers import FormSerializers
from apps.clubs.serializer.invite.invite_serializers import (
    AcceptInviteInfoSerializer,
    AcceptInviteSerializer,
    InviteCreateSerializer,
    InviteListSerializer,
    UpdateInviteStatusSerializer,
)
from apps.clubs.serializer.membership.form.application import (
    ApplicationApproveSerializer, ApplicationReviewSerializer, MembershipBulkApproveSerializer)
from apps.clubs.serializer.membership.m_serializers import MembershipApplicationSerializer
from apps.clubs.serializer.membership.member_detail import MemberDetailSerializer
from apps.clubs.services.club.club_service import ClubService
from apps.clubs.services.invite_service import InviteService
from apps.clubs.services.membership.membership_service import MembershipService
from apps.clubs.services.membership.leave_service import LeaveService
from apps.clubs.serializer.membership.leave import LeaveApplicationSerializer, LeaveRequestSerializer
from apps.clubs.serializer.membership.sanction import (
    MemberSanctionSerializer,
    MySanctionStatusSerializer,
    SanctionReasonSerializer,
    TimeoutSerializer,
)
from apps.clubs.services.membership.moderation_service import ModerationService

__all__ = [
    # join / leave / members
    "ClubJoinView",
    "LeaveClubView",
    "MemberDetailAPIView",
    # applications
    "ApplyForMembershipAPIView",
    "MA_ListCreateAPIView",
    "MA_RetreiveAPIView",
    "MA_ApproveAPIView",
    "MA_InterviewAPIView",
    "MA_RejectAPIView",
    "MA_ReviewAPIView",
    "MA_WithdrawAPIView",
    "MA_BulkApproveAPIView",
    "MA_BulkRejectAPIView",
    "MA_ApplicationResponses",
    # leave requests
    "LeaveApplicationListCreateAPIView",
    "MyLeaveApplicationsAPIView",
    "LeaveApplicationDetailAPIView",
    "LeaveApplicationApproveAPIView",
    "LeaveApplicationRejectAPIView",
    "LeaveApplicationWithdrawAPIView",
    # invites
    "ListInvitesAPIView",
    "AcceptInviteAPIView",
    "RetreiveInviteByCodeAPIView",
    "UpdateInviteStatusAPIView",
    "RemoveInviteAPIView",
    # moderation
    "KickMemberAPIView",
    "BanMemberAPIView",
    "TimeoutMemberAPIView",
    "SanctionListAPIView",
    "MySanctionStatusAPIView",
]


# ===========================================================================
# Join / leave / member details
# ===========================================================================

class ClubJoinView(ServiceMixin[ClubService], generics.GenericAPIView):
    """POST /clubs/<pk>/join/ -> 201 membership, or 303 + application_url when the club needs an application."""
    service_class = ClubService
    serializer_class = ClubJoinSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request: Request, pk: str) -> Response:
        self.get_serializer(data=request.data).is_valid(raise_exception=True)

        service = self.get_service()
        club = service.get_club(pk)
        membership = service.join(club)

        if membership is None:
            # Application clubs: show the submission message; with a form the
            # user must fill it in on apply/, without one a message is enough.
            return Response({
                "detail": service.policy_for(club).can_join().reason,
                "application_url": request.build_absolute_uri(reverse("clubs:apply_for_club", args=[club.pk])),
                "has_form": service.has_application_form(club),
            }, status=status.HTTP_303_SEE_OTHER)

        # The club the user just joined (this used to serialize the membership and crash).
        return Response(ClubMinimalSerializer(club, context={"request": request}).data, status=status.HTTP_201_CREATED)


class LeaveClubView(ServiceMixin[LeaveService], APIView):
    """
    DELETE /clubs/<pk>/leave/ {reason?}
      -> 204 when you left right away
      -> 202 + the leave request when the club requires one (leave_application=True)
    """
    service_class = LeaveService
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request: Request, pk: str) -> Response:
        club = ClubService.from_request(request).get_club(pk)
        result = self.get_service().leave(club, reason=request.data.get("reason"))
        if result.left:
            return Response(status=status.HTTP_204_NO_CONTENT)
        return Response({
            "detail": "Leave request sent. An admin will review it.",
            "leave_application": LeaveApplicationSerializer(
                result.application, context={"request": request}).data,
        }, status=status.HTTP_202_ACCEPTED)


class MemberDetailAPIView(ServiceMixin[MembershipService], APIView):
    """GET /clubs/<pk>/members/<username>/ -> one member's full details (members only)."""
    service_class = MembershipService
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request: Request, pk: str, username: str) -> Response:
        club = ClubService.from_request(request).get_club(pk)
        membership = self.get_service().get_member_detail(club, username)
        return ApiResponse(MemberDetailSerializer(membership, context={"request": request}).data)


# ===========================================================================
# Membership applications
# ===========================================================================

class _ApplicationViewMixin(ServiceMixin[ClubService]):
    service_class = ClubService
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = MembershipApplicationSerializer

    def club(self):
        return self.get_service().get_club(self.kwargs["pk"])  # type: ignore


class ApplyForMembershipAPIView(_ApplicationViewMixin, generics.GenericAPIView):
    """
    GET  /clubs/<pk>/apply/ -> {"form": active form or null} for people who can join
    POST /clubs/<pk>/apply/ -> submit an application (clubs that need one)
    """
    serializer_class = MembershipApplicationCreateSerializer

    def get(self, request: Request, pk: str) -> Response:
        form = self.get_service().get_application_form(self.club())
        data = FormSerializers(
            form, context={"request": request}).data if form else None
        return Response({"form": data}, status=status.HTTP_200_OK)

    def post(self, request: Request, pk: str) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        service = self.get_service()
        application = service.apply_to_club(
            self.club(),
            service.require_actor(),
            message=serializer.validated_data.get("message"),
            answers=serializer.validated_data.get("answers", []),
        )
        # Auto-accept clubs approve on submit, so the applicant is already a member.
        accepted = application.status == ApplicationStatus.APPROVED
        return Response({
            "detail": (f"Your application was accepted. Welcome to {application.club.name}!"
                       if accepted else "Your application has been submitted."),
            "is_member": accepted,
            "application": MembershipApplicationSerializer(application, context={"request": request}).data,
        }, status=status.HTTP_201_CREATED)


class MA_ListCreateAPIView(_ApplicationViewMixin, generics.ListAPIView):
    """GET /clubs/<pk>/applications/ -> all applications (applications.review)"""

    pagination_class = pagination.StandardResultsSetPagination

    def get_queryset(self) -> QuerySet[MembershipApplication]:
        return self.get_service().get_membership_applications(
            self.club(), status=self.request.query_params.get("status") or None).order_by("-created_at")


class MA_RetreiveAPIView(_ApplicationViewMixin, generics.GenericAPIView):
    """GET /clubs/<pk>/applications/<application_pk>/ (applications.review)"""

    def get(self, request: Request, pk: str, application_pk: str) -> Response:
        application = self.get_service().get_application(self.club(), application_pk)
        return Response(self.get_serializer(application).data)


class MA_ApplicationResponses(_ApplicationViewMixin, generics.GenericAPIView):
    """GET /clubs/<pk>/applications/<application_pk>/responses/ -> the submitted answers (applications.review)"""

    def get(self, request: Request, pk: str, application_pk: str) -> Response:
        application = self.get_service().get_application(self.club(), application_pk)
        return Response(self.get_serializer(application).data.get("submission"), status=status.HTTP_200_OK)


class MA_ApproveAPIView(_ApplicationViewMixin, generics.GenericAPIView):
    """POST /clubs/<pk>/applications/<application_pk>/approve/ {unit_ids?} (applications.review)

    unit_ids is optional: the new member is placed in those units."""

    def post(self, request: Request, pk: str, application_pk: str) -> Response:
        body = ApplicationApproveSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        service = self.get_service()
        application = service.get_application(self.club(), application_pk)
        application = service.approve_application(
            application, service.require_actor(), unit_ids=body.validated_data["unit_ids"])
        return Response(self.get_serializer(application).data, status=status.HTTP_200_OK)


class MA_InterviewAPIView(_ApplicationViewMixin, generics.GenericAPIView):
    """POST /clubs/<pk>/applications/<application_pk>/interview/ (applications.review)"""

    def post(self, request: Request, pk: str, application_pk: str) -> Response:
        service = self.get_service()
        application = service.get_application(self.club(), application_pk)
        application = service.interview_application(application, service.require_actor())
        return Response(self.get_serializer(application).data, status=status.HTTP_200_OK)


class MA_ReviewAPIView(_ApplicationViewMixin, generics.GenericAPIView):
    """POST /clubs/<pk>/applications/review/ (applications.review)

    {"action": "approve" | "interview" | "reject", "application_ids": [...], "unit_ids": [...]}
    -> {"done": [ids], "skipped": [{"id", "reason"}]}. Each application is
    checked on its own, so one that can't take the action doesn't stop the rest.
    """
    serializer_class = ApplicationReviewSerializer

    def post(self, request: Request, pk: str) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        result = self.get_service().bulk_review(
            self.club(), data["action"], data["application_ids"], unit_ids=data["unit_ids"])
        return Response(result, status=status.HTTP_200_OK)


class MA_RejectAPIView(_ApplicationViewMixin, generics.GenericAPIView):
    """POST /clubs/<pk>/applications/<application_pk>/reject/ (applications.review)"""

    def post(self, request: Request, pk: str, application_pk: str) -> Response:
        service = self.get_service()
        application = service.get_application(self.club(), application_pk)
        application = service.reject_application(
            application, service.require_actor())
        return Response(self.get_serializer(application).data, status=status.HTTP_200_OK)


class MA_WithdrawAPIView(_ApplicationViewMixin, generics.GenericAPIView):
    """POST /clubs/<pk>/applications/<application_pk>/withdraw/ (the applicant, while pending)"""

    def post(self, request: Request, pk: str, application_pk: str) -> Response:
        application = self.get_service().withdraw(self.club(), application_pk)
        return Response(self.get_serializer(application).data, status=status.HTTP_200_OK)


class MA_BulkApproveAPIView(_ApplicationViewMixin, generics.GenericAPIView):
    """POST /clubs/<pk>/applications/bulk-approve/ {application_ids} (applications.review)"""
    serializer_class = MembershipBulkApproveSerializer

    def post(self, request: Request, pk: str) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        count = self.get_service().bulk_approve(
            self.club(), serializer.validated_data["application_ids"])
        return Response({
            "detail": f"Successfully approved {count} applications.",
            "updated_count": count,
        }, status=status.HTTP_200_OK)


class MA_BulkRejectAPIView(_ApplicationViewMixin, generics.GenericAPIView):
    """POST /clubs/<pk>/applications/bulk-reject/ {application_ids} (applications.review)"""
    serializer_class = MembershipBulkApproveSerializer

    def post(self, request: Request, pk: str) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        count = self.get_service().bulk_reject(
            self.club(), serializer.validated_data["application_ids"])
        return Response({
            "detail": f"Successfully rejected {count} applications.",
            "updated_count": count,
        }, status=status.HTTP_200_OK)


# ===========================================================================
# Leave requests (clubs with preferences.leave_application=True)
# ===========================================================================

class _LeaveViewMixin(ServiceMixin[LeaveService]):
    service_class = LeaveService
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = LeaveApplicationSerializer

    def club(self):
        return ClubService.from_request(self.request).get_club(self.kwargs["pk"])


class LeaveApplicationListCreateAPIView(_LeaveViewMixin, generics.GenericAPIView):
    """
    GET  /clubs/<pk>/leave-applications/?status= -> the club's leave requests (leaves.review)
    POST /clubs/<pk>/leave-applications/ {reason?} -> ask to leave (any member but the owner)
    """

    def get_queryset(self) -> QuerySet[LeaveApplication]:
        return self.get_service().list_for_club(self.club(), status=self.request.query_params.get("status"))

    def get_serializer_class(self):
        return LeaveRequestSerializer if self.request.method == "POST" else LeaveApplicationSerializer

    def get(self, request: Request, pk: str) -> Response:
        applications = self.get_service().list_for_club(
            self.club(), status=request.query_params.get("status"))
        return Response(LeaveApplicationSerializer(applications, many=True, context={"request": request}).data)

    def post(self, request: Request, pk: str) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        application = self.get_service().request_leave(
            self.club(), reason=serializer.validated_data.get("reason"))
        return Response(LeaveApplicationSerializer(application, context={"request": request}).data,
                        status=status.HTTP_201_CREATED)


class MyLeaveApplicationsAPIView(_LeaveViewMixin, generics.GenericAPIView):
    """GET /clubs/<pk>/leave-applications/me/ -> your own leave requests, newest first"""

    def get_queryset(self) -> QuerySet[LeaveApplication]:
        return self.get_service().list_for_club(self.club(), status=self.request.query_params.get("status"))

    def get(self, request: Request, pk: str) -> Response:
        applications = self.get_service().my_requests(self.club())
        return Response(LeaveApplicationSerializer(applications, many=True, context={"request": request}).data)


class LeaveApplicationDetailAPIView(_LeaveViewMixin, generics.GenericAPIView):
    """GET /clubs/<pk>/leave-applications/<leave_pk>/ (reviewers, or the applicant)"""

    def get_queryset(self) -> QuerySet[LeaveApplication]:
        return self.get_service().list_for_club(self.club(), status=self.request.query_params.get("status"))

    def get(self, request: Request, pk: str, leave_pk: str) -> Response:
        application = self.get_service().get(self.club(), leave_pk)
        return Response(self.get_serializer(application).data)


class LeaveApplicationApproveAPIView(_LeaveViewMixin, generics.GenericAPIView):
    """POST /clubs/<pk>/leave-applications/<leave_pk>/approve/
    (leaves.review, not your own, must outrank the member). Snapshots and clears roles, sets left_at."""

    def get_queryset(self) -> QuerySet[LeaveApplication]:
        return self.get_service().list_for_club(self.club(), status=self.request.query_params.get("status"))

    def post(self, request: Request, pk: str, leave_pk: str) -> Response:
        application = self.get_service().approve(self.club(), leave_pk)
        return Response(self.get_serializer(application).data, status=status.HTTP_200_OK)


class LeaveApplicationRejectAPIView(_LeaveViewMixin, generics.GenericAPIView):
    """POST /clubs/<pk>/leave-applications/<leave_pk>/reject/ (same rules as approve)"""

    def get_queryset(self) -> QuerySet[LeaveApplication]:
        return self.get_service().list_for_club(self.club(), status=self.request.query_params.get("status"))

    def post(self, request: Request, pk: str, leave_pk: str) -> Response:
        application = self.get_service().reject(self.club(), leave_pk)
        return Response(self.get_serializer(application).data, status=status.HTTP_200_OK)


class LeaveApplicationWithdrawAPIView(_LeaveViewMixin, generics.GenericAPIView):
    """POST /clubs/<pk>/leave-applications/<leave_pk>/withdraw/ (the applicant, while pending)"""

    def get_queryset(self) -> QuerySet[LeaveApplication]:
        return self.get_service().list_for_club(self.club(), status=self.request.query_params.get("status"))

    def post(self, request: Request, pk: str, leave_pk: str) -> Response:
        application = self.get_service().withdraw(self.club(), leave_pk)
        return Response(self.get_serializer(application).data, status=status.HTTP_200_OK)


# ===========================================================================
# Invites
# ===========================================================================

def _invite_message(invite: Invite, action: str) -> str:
    if action == "already_joined":
        return "You have already joined this club"
    return f"You have been invited to join {invite.club.name} by {invite.created_by.username}"


class ListInvitesAPIView(ServiceMixin[InviteService], generics.GenericAPIView[Invite]):
    """
    GET  /clubs/<pk>/invites/ -> every invite of the club (invites.manage)
    POST /clubs/<pk>/invites/ -> create an invite (invites.create)
    """
    service_class = InviteService
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = pagination.StandardResultsSetPagination

    def get_serializer_class(self) -> type[serializers.Serializer]:
        return InviteCreateSerializer if self.request.method == "POST" else InviteListSerializer

    def get(self, request: Request, pk: str) -> Response:
        club = ClubService.from_request(request).get_club(pk)
        service = self.get_service()
        invites = service.list_club_invites(club)
        page = self.paginate_queryset(invites)
        manageable = service.manageable_invite_ids(club, page)
        serializer = InviteListSerializer(
            page, many=True, context={**self.get_serializer_context(), "manageable_invite_ids": manageable})
        return self.get_paginated_response(serializer.data)

    def post(self, request: Request, pk: str) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        invite = self.get_service().create(InviteAttrs(
            club_id=pk,
            event_id=serializer.validated_data["event_id"],
            message=serializer.validated_data["message"],
            invite_type=serializer.validated_data["invite_type"],
            role_id=serializer.validated_data["role_id"],
            expires_at=None,
            expires_in=serializer.validated_data["expires_in"],
            max_uses=serializer.validated_data["max_uses"],
        ))
        # The creator always manages their own new invite.
        return Response(InviteListSerializer(invite, context={
                            "request": request, "manageable_invite_ids": {invite.pk}}).data,
                        status=status.HTTP_201_CREATED)


class RetreiveInviteByCodeAPIView(ServiceMixin[InviteService], generics.GenericAPIView[Invite]):
    """GET /clubs/invites/<code>/ -> invite info and what the viewer can do (login / already_joined / accept)."""
    service_class = InviteService
    permission_classes = [permissions.AllowAny]
    serializer_class = AcceptInviteInfoSerializer

    def get(self, request: Request, invite_code: str) -> Response:
        service = self.get_service()
        invite = service.get_by_code(invite_code)
        action = service.invite_action(invite)
        return Response({
            "detail": _invite_message(invite, action),
            "action": action,
            "data": self.get_serializer(invite).data,
        }, status=status.HTTP_200_OK)


class AcceptInviteAPIView(ServiceMixin[InviteService], generics.GenericAPIView[Invite]):
    """
    GET   /clubs/<pk>/invites/<code>/accept/ -> invite info (401 + action=login when signed out)
    PATCH /clubs/<pk>/invites/<code>/accept/ -> accept as the signed-in user
    """
    service_class = InviteService

    def get_serializer_class(self) -> type[serializers.Serializer]:
        return AcceptInviteInfoSerializer if self.request.method == "GET" else AcceptInviteSerializer

    def get_permissions(self) -> list[permissions.BasePermission]:
        if self.request.method == "GET":
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]

    def get(self, request: Request, pk: str, invite_code: str) -> Response:
        service = self.get_service()
        invite = service.get_by_code(invite_code)

        if invite.is_expired:
            return Response({"detail": "Expired invitation. Ask the admin to send a new one."},
                            status=status.HTTP_400_BAD_REQUEST)

        action = service.invite_action(invite)
        return Response({
            "detail": _invite_message(invite, action),
            "action": action,
            "data": self.get_serializer(invite).data,
        }, status=status.HTTP_401_UNAUTHORIZED if action == "login" else status.HTTP_200_OK)

    def patch(self, request: Request, pk: str, invite_code: str) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        invite = self.get_service().accept_invite(
            serializer.validated_data["code"])
        return Response(AcceptInviteInfoSerializer(invite, context={"request": request}).data,
                        status=status.HTTP_200_OK)


class UpdateInviteStatusAPIView(ServiceMixin[InviteService], generics.GenericAPIView[Invite]):
    """PATCH /clubs/<pk>/invites/<code>/pause/ {status} (invites.manage)"""
    service_class = InviteService
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = UpdateInviteStatusSerializer

    def patch(self, request: Request, pk: str, invite_code: str) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        self.get_service().update_invite_status(
            invite_code, InviteStatus(serializer.validated_data["status"]))
        return Response(status=status.HTTP_200_OK)


class RemoveInviteAPIView(ServiceMixin[InviteService], generics.GenericAPIView[Invite]):
    """DELETE /clubs/<pk>/invites/<code>/remove/ (invites.manage)"""
    service_class = InviteService
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request: Request, pk: str, invite_code: str) -> Response:
        self.get_service().remove_invite(invite_code)
        return Response(status=status.HTTP_204_NO_CONTENT)


# ===========================================================================
# Moderation: kick, ban, timeout
# ===========================================================================

def _bool_param(value: str | None) -> bool | None:
    if value is None or value == "":
        return None
    return value.lower() in ("1", "true", "yes")


class _ModerationViewMixin(ServiceMixin[ModerationService]):
    service_class = ModerationService
    permission_classes = [permissions.IsAuthenticated]

    def club(self):
        return ClubService.from_request(self.request).get_club(self.kwargs["pk"])  # type: ignore[attr-defined]


class KickMemberAPIView(_ModerationViewMixin, generics.GenericAPIView):
    """POST /clubs/<pk>/members/<username>/kick/ {reason?} (members.kick, must outrank)"""
    serializer_class = SanctionReasonSerializer

    def post(self, request: Request, pk: str, username: str) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        sanction = self.get_service().kick(self.club(), username, reason=serializer.validated_data["reason"])
        return Response(MemberSanctionSerializer(sanction).data, status=status.HTTP_201_CREATED)


class BanMemberAPIView(_ModerationViewMixin, generics.GenericAPIView):
    """
    POST   /clubs/<pk>/members/<username>/ban/ {reason?} -> ban (members.ban); works on non-members
    DELETE /clubs/<pk>/members/<username>/ban/           -> unban (members.ban)
    """
    serializer_class = SanctionReasonSerializer

    def post(self, request: Request, pk: str, username: str) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        sanction = self.get_service().ban(self.club(), username, reason=serializer.validated_data["reason"])
        return Response(MemberSanctionSerializer(sanction).data, status=status.HTTP_201_CREATED)

    def delete(self, request: Request, pk: str, username: str) -> Response:
        sanction = self.get_service().unban(self.club(), username)
        return Response(MemberSanctionSerializer(sanction).data, status=status.HTTP_200_OK)


class TimeoutMemberAPIView(_ModerationViewMixin, generics.GenericAPIView):
    """
    POST   /clubs/<pk>/members/<username>/timeout/ {duration_minutes, reason?} (members.kick)
    DELETE /clubs/<pk>/members/<username>/timeout/ -> lift it early (members.kick)
    """
    serializer_class = TimeoutSerializer

    def post(self, request: Request, pk: str, username: str) -> Response:
        from datetime import timedelta
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        sanction = self.get_service().timeout(
            self.club(), username,
            duration=timedelta(minutes=serializer.validated_data["duration_minutes"]),
            reason=serializer.validated_data["reason"],
        )
        return Response(MemberSanctionSerializer(sanction).data, status=status.HTTP_201_CREATED)

    def delete(self, request: Request, pk: str, username: str) -> Response:
        sanction = self.get_service().lift_timeout(self.club(), username)
        return Response(MemberSanctionSerializer(sanction).data, status=status.HTTP_200_OK)


class SanctionListAPIView(_ModerationViewMixin, generics.ListAPIView):
    """GET /clubs/<pk>/sanctions/?type=kick|ban|timeout&active=true&username=... (members.kick)"""
    serializer_class = MemberSanctionSerializer
    pagination_class = pagination.StandardResultsSetPagination

    def get_queryset(self):
        params = self.request.query_params
        return self.get_service().list_for_club(
            self.club(),
            type=params.get("type") or None,
            active=_bool_param(params.get("active")),
            username=params.get("username") or None,
        )


class MySanctionStatusAPIView(_ModerationViewMixin, APIView):
    """GET /clubs/<pk>/sanctions/me/ -> am I banned or timed out here?"""

    def get(self, request: Request, pk: str) -> Response:
        return Response(MySanctionStatusSerializer(self.get_service().my_status(self.club())).data)
