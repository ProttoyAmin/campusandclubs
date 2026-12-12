"""connections/requests/...  follow requests to and from you."""
from rest_framework.request import Request
from rest_framework.response import Response

from core.response import ok

from ..schema import (
    accept_all_schema,
    accept_request_schema,
    received_requests_schema,
    reject_request_schema,
    sent_requests_schema,
)
from ..serializers import FollowRequestSerializer, SentFollowRequestSerializer
from ..services import FollowService
from .base import ConnectionViewSet


class FollowRequestViewSet(ConnectionViewSet):
    service_class = FollowService

    @received_requests_schema
    def received(self, request: Request) -> Response:
        return self.page(request, self.get_service().received_requests(), FollowRequestSerializer)

    @sent_requests_schema
    def sent(self, request: Request) -> Response:
        return self.page(request, self.get_service().sent_requests(), SentFollowRequestSerializer)

    @accept_request_schema
    def accept(self, request: Request, user_id=None) -> Response:
        return self.relationship(self.get_service().accept(user_id), "Request accepted.")

    @reject_request_schema
    def reject(self, request: Request, user_id=None) -> Response:
        return self.relationship(self.get_service().reject(user_id), "Request declined.")

    @accept_all_schema
    def accept_all(self, request: Request) -> Response:
        n = self.get_service().accept_all()
        return ok({"accepted": n}, f"Accepted {n} request{'s' if n != 1 else ''}.")
