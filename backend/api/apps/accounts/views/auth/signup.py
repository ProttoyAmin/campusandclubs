from rest_framework import status
from rest_framework.request import Request

from core.response import ok
from core.views.base import AuthAPIView

from ...schema.auth import (
    confirm_signup_email_schema,
    register_schema,
    resend_signup_email_schema,
)
from ...serializers.auth import (
    ConfirmCodeSerializer,
    SignupResponseSerializer,
    SignupSerializer,
)
from ...serializers.user import UserMinimalSerializer
from ...services.auth import AuthService


class SignUpView(AuthAPIView):
    @register_schema
    def post(self, request: Request):
        s = SignupSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        result = AuthService().signup(request._request, data=s.validated_data)
        return ok(
            SignupResponseSerializer(result).data,
            "Verification code sent." if result.verification_required else "Signed up.",
            status_code=status.HTTP_201_CREATED,
        )


class ConfirmEmailCodeView(AuthAPIView):
    """The code sent after sign-up (or a login that needs a verified email)."""

    @confirm_signup_email_schema
    def post(self, request: Request):
        s = ConfirmCodeSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        result = AuthService().confirm_email_code(request._request, s.validated_data["code"])
        return ok({
            "authenticated": result.authenticated,
            "user": UserMinimalSerializer(result.user, context={"request": request}).data if result.user else None,
        }, "Email verified.")


class ResendEmailCodeView(AuthAPIView):
    @resend_signup_email_schema
    def post(self, request: Request):
        data = AuthService().resend_email_code(request._request)
        return ok(data, "Verification code sent.")
