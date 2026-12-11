from rest_framework import permissions, viewsets
from rest_framework.request import Request
from rest_framework.response import Response

from core.mixins import ServiceMixin
from core.response import ok

from ...schema.account import get_preferences_schema, update_preferences_schema
from ...serializers.user import UserPreferencesSerializer
from ...services import PreferenceService


class PreferenceViewSet(ServiceMixin[PreferenceService], viewsets.ViewSet):
    """accounts/me/preference/  GET · PATCH show_in_search, default_post_visibility.
    Privacy (online status, messages, read receipts) is under me/privacy/."""
    service_class = PreferenceService
    permission_classes = [permissions.IsAuthenticated]

    @get_preferences_schema
    def retrieve(self, request: Request) -> Response:
        return ok(UserPreferencesSerializer(self.get_service().get()).data)

    @update_preferences_schema
    def partial_update(self, request: Request) -> Response:
        s = UserPreferencesSerializer(data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        preference = self.get_service().update(s.validated_data)
        return ok(UserPreferencesSerializer(preference).data, "Preferences saved.")
