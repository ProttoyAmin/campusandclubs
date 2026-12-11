from rest_framework.request import Request

from core.response import ok
from core.views.base import AuthAPIView

from ...schema.auth import (
    complete_provider_signup_schema,
    pending_provider_signup_schema,
    provider_login_schema,
)
from ...serializers.auth import ProviderSignupSerializer
from ...serializers.user import ProviderTokenSerializer
from ...services.auth import SocialAccountService
from .responses import auth_response


class ProviderLoginView(AuthAPIView):
    @provider_login_schema
    def post(self, request: Request):
        s = ProviderTokenSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        state = SocialAccountService().login_with_provider(request._request, s.validated_data)
        return auth_response(state, "Signed in." if state.authenticated else "Additional step required.")


class ProviderSignupView(AuthAPIView):
    @pending_provider_signup_schema
    def get(self, request: Request):
        return ok(SocialAccountService().get_pending_provider_signup(request._request))

    @complete_provider_signup_schema
    def post(self, request: Request):
        s = ProviderSignupSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        state = SocialAccountService().complete_provider_signup(request._request, s.validated_data)
        return auth_response(state, "Signed in." if state.authenticated else "Additional step required.")
