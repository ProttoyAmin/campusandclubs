from rest_framework.request import Request

from core.response import ok
from core.views.base import AuthAPIView

from ...schema.auth import (
    config_schema,
    end_session_schema,
    logout_schema,
    session_schema,
)
from ...services.auth import AuthService
from .responses import auth_response


class ConfigAPIView(AuthAPIView):
    """allauth's configuration (login methods, providers) for the client."""

    @config_schema
    def get(self, request: Request):
        return ok(AuthService().get_config(request._request))


class SessionView(AuthAPIView):
    """GET the auth state; DELETE signs out."""

    @session_schema
    def get(self, request: Request):
        return auth_response(AuthService().get_state(request._request), "Session state.")

    @end_session_schema
    def delete(self, request: Request):
        return auth_response(AuthService().logout(request._request), "Signed out.")


class LogoutView(AuthAPIView):
    """accounts/logout/: DELETE signs out (same as DELETE session/)."""
    http_method_names = ["delete", "options"]

    @logout_schema
    def delete(self, request: Request):
        return auth_response(AuthService().logout(request._request), "Signed out.")
