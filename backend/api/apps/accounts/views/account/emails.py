from rest_framework.request import Request
from rest_framework.response import Response

from core.response import ok

from ...schema.account import (
    add_email_schema,
    confirm_email_schema,
    list_emails_schema,
    make_primary_email_schema,
    remove_email_schema,
    resend_email_code_schema,
)
from ...serializers.user import ConfirmCodeSerializer, EmailSerializerInput
from ...services import EmailAddressService
from .base import AccountAPIView


def _email(request: Request) -> str:
    s = EmailSerializerInput(data=request.data)
    s.is_valid(raise_exception=True)
    return s.validated_data["email"]


class EmailAddressesView(AccountAPIView[EmailAddressService]):
    """GET list · POST add (sends a code) · PATCH make primary · DELETE remove."""
    service_class = EmailAddressService

    @list_emails_schema
    def get(self, request: Request) -> Response:
        return ok(self.get_service().list())

    @add_email_schema
    def post(self, request: Request) -> Response:
        return ok(self.get_service().add(_email(request)), "Verification code sent.")

    @make_primary_email_schema
    def patch(self, request: Request) -> Response:
        return ok(self.get_service().make_primary(_email(request)), "Primary email updated.")

    @remove_email_schema
    def delete(self, request: Request) -> Response:
        return ok(self.get_service().remove(_email(request)), "Email removed.")


class ConfirmEmailView(AccountAPIView[EmailAddressService]):
    service_class = EmailAddressService

    @confirm_email_schema
    def post(self, request: Request) -> Response:
        s = ConfirmCodeSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        emails = self.get_service().confirm(s.validated_data["code"])
        return ok({"emails": emails}, "Email verified.")


class ResendEmailCodeView(AccountAPIView[EmailAddressService]):
    service_class = EmailAddressService

    @resend_email_code_schema
    def post(self, request: Request) -> Response:
        return ok(self.get_service().resend_code(_email(request)), "Verification code sent.")
