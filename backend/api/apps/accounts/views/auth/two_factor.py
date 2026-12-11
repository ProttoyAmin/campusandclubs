from rest_framework.request import Request

from core.views.base import AuthAPIView

from ...schema.auth import two_factor_authenticate_schema
from ...serializers.user import TwoFactorCodeSerializer
from ...services.auth import AuthService
from .responses import auth_response, signed_in_message


class TwoFactorAuthenticateView(AuthAPIView):
    """POST {code}: the second sign-in step when pending_stage is "mfa_authenticate"."""

    @two_factor_authenticate_schema
    def post(self, request: Request):
        s = TwoFactorCodeSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        state = AuthService().authenticate_two_factor(request._request, s.validated_data["code"])
        return auth_response(state, signed_in_message(state))
