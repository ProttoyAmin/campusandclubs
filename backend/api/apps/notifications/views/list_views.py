from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.request import Request

from apps.notifications.schema import NotificationCountsResponse, NotificationPageResponse
from apps.notifications.serializers import NotificationListParamsSerializer, NotificationSerializer
from core.response.api_response import ok

from ._base import NotificationAPIView


class NotificationListView(NotificationAPIView):
    """GET /notifications/?verb=&unread=&page= : my notifications, newest activity first."""

    @extend_schema(
        operation_id="notifications_list",
        parameters=[NotificationListParamsSerializer, OpenApiParameter("page", int), OpenApiParameter("page_size", int)],
        responses=NotificationPageResponse,
    )
    def get(self, request: Request):
        params = NotificationListParamsSerializer(data=request.query_params)
        params.is_valid(raise_exception=True)
        queryset = self.get_service().list(**params.validated_data)
        return ok(self.page_of(queryset, NotificationSerializer))


class FollowRequestNotificationListView(NotificationAPIView):
    """GET /notifications/follow-requests/ : follow-request notices only."""

    @extend_schema(
        operation_id="notifications_follow_requests",
        parameters=[OpenApiParameter("page", int), OpenApiParameter("page_size", int)],
        responses=NotificationPageResponse,
    )
    def get(self, request: Request):
        return ok(self.page_of(self.get_service().follow_requests(), NotificationSerializer))


class NotificationCountsView(NotificationAPIView):
    """GET /notifications/counts/ : badge numbers."""

    @extend_schema(operation_id="notifications_counts", responses=NotificationCountsResponse)
    def get(self, request: Request):
        return ok(self.get_service().counts())
