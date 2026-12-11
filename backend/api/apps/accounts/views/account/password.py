from rest_framework.request import Request
from rest_framework.response import Response

from ...schema.account import change_password_schema
from ...serializers.user import ChangePasswordSerializer
from ...services import PasswordService
from ..auth.responses import auth_response
from .base import AccountAPIView


class ChangePasswordView(AccountAPIView[PasswordService]):
    service_class = PasswordService

    @change_password_schema
    def post(self, request: Request) -> Response:
        s = ChangePasswordSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        data = s.validated_data
        state = self.get_service().change(data.get("current_password"), data["new_password1"])
        msg = "Password updated." if state.authenticated else "Password updated. Please sign in again."
        return auth_response(state, msg)
