"""Read / seen / delete. Each change is also pushed to the user's other tabs
(the service calls the publisher), so the response only confirms this tab."""
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request

from apps.notifications.schema import (
    NotificationEmptyResponse,
    NotificationItemResponse,
    NotificationReadResultResponse,
)
from apps.notifications.serializers import NotificationBulkReadSerializer, NotificationSerializer
from core.response.api_response import ok

from ._base import NotificationAPIView


class NotificationDetailView(NotificationAPIView):
    """GET / DELETE /notifications/<id>/"""

    @extend_schema(operation_id="notifications_retrieve", responses=NotificationItemResponse)
    def get(self, request: Request, notification_id):
        notification = self.get_service().get(notification_id)
        return ok(NotificationSerializer(notification, context={"request": request}).data)

    @extend_schema(operation_id="notifications_delete", responses=NotificationEmptyResponse)
    def delete(self, request: Request, notification_id):
        self.get_service().delete(notification_id)
        return ok(None, "Notification deleted.")


class NotificationReadView(NotificationAPIView):
    """POST /notifications/<id>/read/"""

    @extend_schema(operation_id="notifications_mark_read", request=None, responses=NotificationItemResponse)
    def post(self, request: Request, notification_id):
        service = self.get_service()
        service.mark_read(notification_id)
        notification = service.get(notification_id)
        return ok(NotificationSerializer(notification, context={"request": request}).data)


class NotificationUnreadView(NotificationAPIView):
    """POST /notifications/<id>/unread/"""

    @extend_schema(operation_id="notifications_mark_unread", request=None, responses=NotificationItemResponse)
    def post(self, request: Request, notification_id):
        service = self.get_service()
        service.mark_unread(notification_id)
        notification = service.get(notification_id)
        return ok(NotificationSerializer(notification, context={"request": request}).data)


class NotificationBulkReadView(NotificationAPIView):
    """POST /notifications/read/ {ids: [...]}"""

    @extend_schema(operation_id="notifications_mark_many_read", request=NotificationBulkReadSerializer,
                   responses=NotificationReadResultResponse)
    def post(self, request: Request):
        body = NotificationBulkReadSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        service = self.get_service()
        changed = service.mark_many_read(body.validated_data["ids"])
        return ok({"updated": len(changed), "counts": service.counts()})


class NotificationReadAllView(NotificationAPIView):
    """POST /notifications/read-all/"""

    @extend_schema(operation_id="notifications_read_all", request=None, responses=NotificationReadResultResponse)
    def post(self, request: Request):
        service = self.get_service()
        updated = service.mark_all_read()
        return ok({"updated": updated, "counts": service.counts()}, status_code=status.HTTP_200_OK)


class NotificationSeenAllView(NotificationAPIView):
    """POST /notifications/seen-all/ (the panel was opened: clear the badge)."""

    @extend_schema(operation_id="notifications_seen_all", request=None, responses=NotificationReadResultResponse)
    def post(self, request: Request):
        service = self.get_service()
        updated = service.mark_all_seen()
        return ok({"updated": updated, "counts": service.counts()})
