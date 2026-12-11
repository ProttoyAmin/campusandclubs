from rest_framework.request import Request

from core.response import ok
from core.views.base import AuthAPIView

from ...schema.auth import (
    confirm_login_code_schema,
    login_schema,
    request_login_code_schema,
    resend_login_code_schema,
)
from ...serializers.auth import (
    ConfirmCodeSerializer,
    LoginInputSerializer,
    RequestLoginCodeSerializer,
)
from ...services.auth import AuthService
from .responses import auth_response, signed_in_message


class LoginView(AuthAPIView):
    @login_schema
    def post(self, request: Request):
        s = LoginInputSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        state = AuthService().login(request._request, s.validated_data)
        return auth_response(state, signed_in_message(state))


# ---- sign in by emailed code ----------------------------------------------

class RequestLoginCodeView(AuthAPIView):
    @request_login_code_schema
    def post(self, request: Request):
        s = RequestLoginCodeSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        data = AuthService().request_login_code(request._request, s.validated_data["email"])
        return ok(data, "If that email is registered, a code was sent.")


class ConfirmLoginCodeView(AuthAPIView):
    @confirm_login_code_schema
    def post(self, request: Request):
        s = ConfirmCodeSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        state = AuthService().confirm_login_code(request._request, s.validated_data["code"])
        return auth_response(state, signed_in_message(state))


class ResendLoginCodeView(AuthAPIView):
    @resend_login_code_schema
    def post(self, request: Request):
        data = AuthService().resend_login_code(request._request)
        return ok(data, "Verification code sent.")
