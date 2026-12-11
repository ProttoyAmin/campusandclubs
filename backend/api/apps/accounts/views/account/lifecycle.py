from rest_framework import permissions, viewsets
from rest_framework.request import Request
from rest_framework.response import Response

from core.mixins import ServiceMixin

from ...schema.account import deactivate_account_schema, delete_account_schema
from ...serializers.user import DeactivateAccountSerializer, DeleteAccountSerializer
from ...services import AccountLifecycleService
from ..auth.responses import auth_response


class AccountLifecycleViewSet(ServiceMixin[AccountLifecycleService], viewsets.ViewSet):
    """accounts/me/deactivate/ (POST) · accounts/me/delete/ (POST).
    Both sign the user out everywhere and answer with the (signed-out) auth state."""
    service_class = AccountLifecycleService
    permission_classes = [permissions.IsAuthenticated]

    @deactivate_account_schema
    def deactivate(self, request: Request) -> Response:
        s = DeactivateAccountSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        state = self.get_service().deactivate(s.validated_data.get("password"))
        return auth_response(state, "Account deactivated. Sign in again any time to turn it back on.")

    @delete_account_schema
    def delete_account(self, request: Request) -> Response:
        s = DeleteAccountSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        state = self.get_service().delete(d.get("password"), d["confirm"])
        return auth_response(state, "Account deleted.")
