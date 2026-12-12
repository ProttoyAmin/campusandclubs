from rest_framework import permissions, viewsets
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.request import Request
from rest_framework.response import Response

from core.mixins import ServiceMixin
from core.response import ok

from ...schema.account import remove_avatar_schema, upload_avatar_schema
from ...serializers.user import AvatarUploadSerializer, UserProfileSerializer
from ...services import UserService


class AvatarViewSet(ServiceMixin[UserService], viewsets.ViewSet):
    """accounts/me/avatar/  POST a new profile photo (multipart `file`) · DELETE it.
    Both answer with my updated profile."""
    service_class = UserService
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    @upload_avatar_schema
    def upload(self, request: Request) -> Response:
        s = AvatarUploadSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        me = self.get_service().set_avatar(s.validated_data["file"])
        return ok(UserProfileSerializer(me, context={"request": request}).data, "Profile photo updated.")

    @remove_avatar_schema
    def remove(self, request: Request) -> Response:
        me = self.get_service().remove_avatar()
        return ok(UserProfileSerializer(me, context={"request": request}).data, "Profile photo removed.")
