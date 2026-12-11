from rest_framework.request import Request
from rest_framework.response import Response

from core.response import ok

from ...schema.account import (
    list_sessions_schema,
    revoke_other_sessions_schema,
    revoke_session_schema,
)
from ...serializers.user import RevokeSessionSerializer, UserSessionsSerializer
from ...services import SessionService
from .base import AccountAPIView


def _rows(rows, request: Request):
    return UserSessionsSerializer(rows, many=True, context={"request": request}).data


class SessionsView(AccountAPIView[SessionService]):
    """GET my signed-in devices · DELETE ?id=<session id> signs one out."""
    service_class = SessionService

    @list_sessions_schema
    def get(self, request: Request) -> Response:
        return ok(_rows(self.get_service().list(), request))

    @revoke_session_schema
    def delete(self, request: Request) -> Response:
        s = RevokeSessionSerializer(data=request.query_params)
        s.is_valid(raise_exception=True)
        rows = self.get_service().revoke(s.validated_data["id"])
        return ok(_rows(rows, request), "Session ended.")


class RevokeOtherSessionsView(AccountAPIView[SessionService]):
    service_class = SessionService

    @revoke_other_sessions_schema
    def post(self, request: Request) -> Response:
        return ok(_rows(self.get_service().revoke_others(), request), "Signed out of other devices.")
