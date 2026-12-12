from rest_framework import permissions, viewsets
from rest_framework.request import Request
from rest_framework.response import Response

from core.mixins import ServiceMixin
from core.pagination import StandardResultsSetPagination
from core.response import ok

from ..serializers import RelationshipSerializer
from ..services.relationship import Relationship


class ConnectionViewSet(ServiceMixin, viewsets.ViewSet):
    """Signed-in only. Lists page; actions answer with the Relationship."""
    permission_classes = [permissions.IsAuthenticated]

    def page(self, request: Request, queryset, serializer_class) -> Response:
        paginator = StandardResultsSetPagination()
        rows = paginator.paginate_queryset(queryset, request, view=self)
        data = serializer_class(rows, many=True, context={"request": request}).data
        return paginator.get_paginated_response(data)

    @staticmethod
    def relationship(rel: Relationship, message: str = "") -> Response:
        return ok(RelationshipSerializer(rel).data, message)
