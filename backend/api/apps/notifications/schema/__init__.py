"""OpenAPI envelopes for the notification endpoints (names are global)."""
from rest_framework import serializers

from apps.notifications.serializers import (
    NotificationCountsSerializer,
    NotificationPageSerializer,
    NotificationReadResultSerializer,
    NotificationSerializer,
)
from core.schema.api_response import api_response

NotificationPageResponse = api_response(NotificationPageSerializer(), name="NotificationPageResponse")
NotificationCountsResponse = api_response(NotificationCountsSerializer(), name="NotificationCountsResponse")
NotificationItemResponse = api_response(NotificationSerializer(), name="NotificationItemResponse")
NotificationReadResultResponse = api_response(NotificationReadResultSerializer(), name="NotificationReadResultResponse")
NotificationEmptyResponse = api_response(serializers.JSONField(allow_null=True), name="NotificationEmptyResponse")
