from django.db.models import QuerySet
from rest_framework import generics, permissions, status
from rest_framework.request import Request
from rest_framework.response import Response

from apps.clubs.models import Club
from apps.communications.models import Email, EmailStatus
from apps.communications.serializers.email.email_serializers import (
    ClubEmailPreviewSerializer,
    ClubEmailSendSerializer,
    ClubEmailDetailSerializer,
    ClubEmailListSerializer,
    ClubEmailStatsSerializer,
    EmailSerializer,
    RenderedEmailSerializer,
)
from apps.communications.services.email.email_service import EmailService
from core.pagination import StandardResultsSetPagination
from core.response import ApiResponse
from core.schema.api_response import api_response
from drf_spectacular.utils import OpenApiParameter, extend_schema
from core.views import ServiceMixin


class SendEmailAPIView(ServiceMixin[EmailService], generics.ListAPIView):
    """GET: emails the signed-in user sent or received. (Sending to a club
    is ClubEmailListCreateView.)"""
    service_class = EmailService
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = StandardResultsSetPagination
    serializer_class = EmailSerializer

    def get_queryset(self) -> QuerySet[Email]:
        return self.get_service().list_emails()


class ClubEmailListCreateView(ServiceMixin[EmailService], generics.GenericAPIView):
    """
    GET  /communications/clubs/<slug>/emails/   emails the club sent, newest
         first, each with delivery stats. ?status=sent|failed|... and
         ?search=<subject> filter it; paginated (?page, ?page_size).
    POST /communications/clubs/<slug>/emails/   email club members:
         {"subject", "body", "member_ids"?, "role_ids"?, "unit_ids"?, "cc"?, "bcc"?}
         (see ClubEmailSendSerializer). The sender is the signed-in user.

    Both need "Send emails". The owner and admins ("Manage members" /
    "Administrator") see every email; anyone else only the ones they sent.
    """
    service_class = EmailService
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = StandardResultsSetPagination

    def get_serializer_class(self):
        return ClubEmailSendSerializer if self.request.method == "POST" else ClubEmailListSerializer

    def _club(self) -> Club:
        return generics.get_object_or_404(Club, slug=self.kwargs["slug"])

    @extend_schema(parameters=[
        OpenApiParameter("status", str, enum=[c.value for c in EmailStatus]),
        OpenApiParameter("search", str, description="Part of the subject."),
    ], responses=ClubEmailListSerializer(many=True))
    def get(self, request: Request, slug: str) -> Response:
        queryset = self.get_service().list_club_emails(
            self._club(),
            status=request.query_params.get("status") or None,
            search=request.query_params.get("search") or None,
        )
        page = self.paginate_queryset(queryset)
        return self.get_paginated_response(ClubEmailListSerializer(page, many=True).data)

    @extend_schema(request=ClubEmailSendSerializer,
                   responses=api_response(ClubEmailDetailSerializer(), name="ClubEmailSentResponse"))
    def post(self, request: Request, slug: str) -> Response:
        serializer = ClubEmailSendSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        club = self._club()
        service = self.get_service()
        email = service.broadcast_to_club(
            club, subject=data["subject"], body=data["body"],
            member_ids=data.get("member_ids"), role_ids=data.get("role_ids"),
            unit_ids=data.get("unit_ids"),
            cc=data.get("cc", []), bcc=data.get("bcc", []))
        email = service.get_club_email(club, email.pk)
        count = email.stat_total  # type: ignore[attr-defined]
        return ApiResponse(ClubEmailDetailSerializer(email).data,
                           message=f"Email queued for {count} recipient{'s' if count != 1 else ''}.",
                           status_code=status.HTTP_201_CREATED)


class ClubEmailDetailView(ServiceMixin[EmailService], generics.GenericAPIView):
    """GET /communications/clubs/<slug>/emails/<email_id>/  one email, its
    stats and every recipient with their delivery timestamps. Same access as
    the list."""
    service_class = EmailService
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = ClubEmailDetailSerializer

    @extend_schema(responses=api_response(ClubEmailDetailSerializer(), name="ClubEmailDetailResponse"))
    def get(self, request: Request, slug: str, email_id: str) -> Response:
        club = generics.get_object_or_404(Club, slug=slug)
        email = self.get_service().get_club_email(club, email_id)
        return ApiResponse(ClubEmailDetailSerializer(email).data)


class ClubEmailStatsView(ServiceMixin[EmailService], generics.GenericAPIView):
    """GET /communications/clubs/<slug>/emails/stats/  totals over the
    emails the viewer can see: how many, by status, and recipient stats."""
    service_class = EmailService
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = ClubEmailStatsSerializer

    @extend_schema(responses=api_response(ClubEmailStatsSerializer(), name="ClubEmailStatsResponse"))
    def get(self, request: Request, slug: str) -> Response:
        club = generics.get_object_or_404(Club, slug=slug)
        return ApiResponse(ClubEmailStatsSerializer(self.get_service().club_email_stats(club)).data)


class ClubEmailPreviewView(ServiceMixin[EmailService], generics.GenericAPIView):
    """POST /communications/clubs/<slug>/emails/preview/  {"subject", "body"}
    -> the email exactly as members would get it: {subject, html, text}."""
    service_class = EmailService
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = ClubEmailPreviewSerializer

    @extend_schema(request=ClubEmailPreviewSerializer,
                   responses=api_response(RenderedEmailSerializer(), name="ClubEmailPreviewResponse"))
    def post(self, request: Request, slug: str) -> Response:
        serializer = ClubEmailPreviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        club = generics.get_object_or_404(Club, slug=slug)
        rendered = self.get_service().preview_club_email(
            club, subject=serializer.validated_data["subject"], body=serializer.validated_data["body"])
        return ApiResponse({"subject": rendered.subject, "html": rendered.html, "text": rendered.text})
