from rest_framework import permissions, viewsets
from rest_framework.request import Request
from rest_framework.response import Response

from core.mixins import ServiceMixin
from core.response import ok

from ...schema.account import (
    activate_authenticator_schema,
    begin_authenticator_schema,
    deactivate_authenticator_schema,
    get_recovery_codes_schema,
    regenerate_recovery_codes_schema,
    two_factor_status_schema,
)
from ...serializers.user import (
    AuthenticatorSetupSerializer,
    RecoveryCodesSerializer,
    TwoFactorCodeSerializer,
    TwoFactorStatusSerializer,
)
from ...services import TwoFactorService


class TwoFactorViewSet(ServiceMixin[TwoFactorService], viewsets.ViewSet):
    """accounts/me/2fa/...

    GET    me/2fa/                     status
    GET    me/2fa/authenticator/       start setup: secret + QR code
    POST   me/2fa/authenticator/       {code} turn on; returns backup codes
    DELETE me/2fa/authenticator/       turn off
    GET    me/2fa/recovery-codes/      show unused backup codes
    POST   me/2fa/recovery-codes/      new set (old ones stop working)

    Changes need a recent sign-in: 403 "reauthentication_required" means
    POST the password to accounts/reauthenticate/ and retry.
    """
    service_class = TwoFactorService
    permission_classes = [permissions.IsAuthenticated]

    @two_factor_status_schema
    def status(self, request: Request) -> Response:
        return ok(TwoFactorStatusSerializer(self.get_service().status()).data)

    @begin_authenticator_schema
    def begin_authenticator(self, request: Request) -> Response:
        return ok(AuthenticatorSetupSerializer(self.get_service().begin_authenticator()).data)

    @activate_authenticator_schema
    def activate_authenticator(self, request: Request) -> Response:
        s = TwoFactorCodeSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        codes = self.get_service().activate_authenticator(s.validated_data["code"])
        return ok(RecoveryCodesSerializer(codes).data, "Two-factor sign-in is on. Save your backup codes.")

    @deactivate_authenticator_schema
    def deactivate_authenticator(self, request: Request) -> Response:
        status = self.get_service().deactivate_authenticator()
        return ok(TwoFactorStatusSerializer(status).data, "Two-factor sign-in is off.")

    @get_recovery_codes_schema
    def recovery_codes(self, request: Request) -> Response:
        return ok(RecoveryCodesSerializer(self.get_service().recovery_codes()).data)

    @regenerate_recovery_codes_schema
    def regenerate_recovery_codes(self, request: Request) -> Response:
        codes = self.get_service().regenerate_recovery_codes()
        return ok(RecoveryCodesSerializer(codes).data, "New backup codes created. The old ones no longer work.")
