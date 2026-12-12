"""connections/users/<id>/block/  block and unblock. The list of people you
blocked is in your privacy settings (accounts/me/privacy/blocked/)."""
from rest_framework.request import Request
from rest_framework.response import Response

from ..schema import block_schema, unblock_schema
from ..services import BlockService
from .base import ConnectionViewSet


class BlockViewSet(ConnectionViewSet):
    service_class = BlockService

    @block_schema
    def block(self, request: Request, user_id=None) -> Response:
        return self.relationship(self.get_service().block(user_id), "Blocked.")

    @unblock_schema
    def unblock(self, request: Request, user_id=None) -> Response:
        return self.relationship(self.get_service().unblock(user_id), "Unblocked.")
