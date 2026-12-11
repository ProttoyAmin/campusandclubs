from typing import Generic, TypeVar

from rest_framework import permissions
from rest_framework.views import APIView

from core.mixins import ServiceMixin
from core.services import BaseService

ServiceT = TypeVar("ServiceT", bound=BaseService)


class AccountAPIView(ServiceMixin[ServiceT], APIView, Generic[ServiceT]):
    """A signed-in user's own account. `self.get_service()` is the view's
    `service_class` bound to the request; services do every check."""
    permission_classes = [permissions.IsAuthenticated]

