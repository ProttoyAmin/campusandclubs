from rest_framework.request import Request

from core.response import ok
from core.views.base import AuthAPIView

from ...schema.auth import (
    confirm_password_reset_schema,
    request_password_reset_schema,
    verify_reset_code_schema,
)
from ...serializers.auth import (
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    VerifyResetCodeSerializer,
)
from ...services.auth import AuthService
from .responses import auth_response


class PasswordResetRequestView(AuthAPIView):
    @request_password_reset_schema
    def post(self, request: Request):
        s = PasswordResetRequestSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        data = AuthService().request_password_reset(request._request, s.validated_data)
        return ok(data, "If that email is registered, a code was sent.")


class PasswordResetVerifyView(AuthAPIView):
    @verify_reset_code_schema
    def post(self, request: Request):
        s = VerifyResetCodeSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        data = AuthService().verify_reset_code(request._request, s.validated_data["code"])
        return ok(data, "Code confirmed.")


class PasswordResetConfirmView(AuthAPIView):
    @confirm_password_reset_schema
    def post(self, request: Request):
        s = PasswordResetConfirmSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        data = s.validated_data
        state = AuthService().confirm_password_reset(request._request, data.get("code"), data["password1"])
        msg = "Password reset." if state.authenticated else "Password reset. Please sign in."
        return auth_response(state, msg)
