from rest_framework import permissions, viewsets
from rest_framework.request import Request
from rest_framework.response import Response

from core.mixins import ServiceMixin
from core.response import ok

from ...schema.account import (
    blocked_profiles_schema,
    get_privacy_schema,
    unblock_profile_schema,
    update_privacy_schema,
)
from ...serializers.user import BlockedProfileSerializer, PrivacySettingsSerializer
from ...services import PrivacyService


class PrivacySettingsViewSet(ServiceMixin[PrivacyService], viewsets.ViewSet):
    """accounts/me/privacy/  GET the settings · PATCH any of them."""
    service_class = PrivacyService
    permission_classes = [permissions.IsAuthenticated]

    @get_privacy_schema
    def retrieve(self, request: Request) -> Response:
        return ok(PrivacySettingsSerializer(self.get_service().get()).data)

    @update_privacy_schema
    def partial_update(self, request: Request) -> Response:
        s = PrivacySettingsSerializer(data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        settings = self.get_service().update(s.validated_data)
        return ok(PrivacySettingsSerializer(settings).data, "Privacy settings saved.")


class BlockedProfilesViewSet(ServiceMixin[PrivacyService], viewsets.ViewSet):
    """accounts/me/privacy/blocked/  GET the list · DELETE <user_id>/ unblocks."""
    service_class = PrivacyService
    permission_classes = [permissions.IsAuthenticated]

    def _list(self, request: Request, rows) -> dict:
        return BlockedProfileSerializer(rows, many=True, context={"request": request}).data

    @blocked_profiles_schema
    def list_blocked(self, request: Request) -> Response:
        return ok(self._list(request, self.get_service().blocked()))

    @unblock_profile_schema
    def destroy(self, request: Request, user_id=None) -> Response:
        rows = self.get_service().unblock(user_id)
        return ok(self._list(request, rows), "Unblocked.")
