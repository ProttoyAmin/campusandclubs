from rest_framework.request import Request
from rest_framework.response import Response

from core.response import ok

from ...schema.account import (
    connect_provider_schema,
    disconnect_provider_schema,
    list_providers_schema,
)
from ...serializers.user import DisconnectProviderSerializer, ProviderTokenSerializer
from ...services import ProviderService
from .base import AccountAPIView


class ProvidersView(AccountAPIView[ProviderService]):
    """GET connected providers · POST connect (Google code or token) ·
    DELETE ?provider=google&account=<uid> disconnect."""
    service_class = ProviderService

    @list_providers_schema
    def get(self, request: Request) -> Response:
        return ok(self.get_service().list())

    @connect_provider_schema
    def post(self, request: Request) -> Response:
        s = ProviderTokenSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        return ok(self.get_service().connect(s.validated_data), "Account connected.")

    @disconnect_provider_schema
    def delete(self, request: Request) -> Response:
        s = DisconnectProviderSerializer(data=request.query_params)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        return ok(self.get_service().disconnect(d["provider"], d["account"]), "Account disconnected.")
