from rest_framework import permissions
from rest_framework.request import Request

from core.views.base import AuthAPIView

from ...serializers.auth import ReauthenticateSerializer
from ...schema.auth import reauthenticate_schema
from ...services.auth import AuthService
from .responses import auth_response


class ReauthenticateView(AuthAPIView):
    """POST {password}: confirm it's still you before a sensitive change.
    Clients call this when an action answers 403 "reauthentication_required",
    then retry the action."""
    permission_classes = [permissions.IsAuthenticated]

    @reauthenticate_schema
    def post(self, request: Request):
        s = ReauthenticateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        state = AuthService().reauthenticate(request._request, s.validated_data["password"])
        return auth_response(state, "Confirmed.")
