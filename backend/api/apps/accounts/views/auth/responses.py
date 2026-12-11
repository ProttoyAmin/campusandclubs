from rest_framework import status

from core.response import ApiResponse, ok

from ...serializers.auth import AuthStateSerializer
from ...services.auth import AuthState


def auth_response(state: AuthState, message: str, http_status: int = status.HTTP_200_OK) -> ApiResponse:
    """{success, message, data: AuthState}: the answer of every auth endpoint."""
    return ok(AuthStateSerializer(state).data, message, status_code=http_status)


def signed_in_message(state: AuthState) -> str:
    return "Signed in." if state.authenticated else "Verification required."
