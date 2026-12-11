from rest_framework.request import Request
from rest_framework.response import Response

from ...schema.account import me_schema, update_me_schema
from ...serializers.user import UserProfileSerializer, UserUpdateSerializer
from ...services import UserService
from .base import AccountAPIView


class MeView(AccountAPIView[UserService]):
    """GET my profile; PATCH any of the fields in UserUpdateSerializer."""
    service_class = UserService

    @me_schema
    def get(self, request: Request) -> Response:
        me = self.get_service().get_me()
        return Response(UserProfileSerializer(me, context={"request": request}).data)

    @update_me_schema
    def patch(self, request: Request) -> Response:
        s = UserUpdateSerializer(data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        me = self.get_service().update_me(s.validated_data)
        return Response(UserProfileSerializer(me, context={"request": request}).data)
