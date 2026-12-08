from typing import ClassVar, Generic, Optional, TypeVar, cast

from rest_framework.request import Request

from core.services.base import BaseService

ServiceT = TypeVar("ServiceT", bound=BaseService)


class ServiceMixin(Generic[ServiceT]):
    """
    Gives a view `get_service()`: a `service_class` instance bound to the
    current request (and, through it, the current user as `service.actor`).
    """
    service_class: ClassVar[Optional[type[BaseService]]] = None

    def get_service(self, request: Optional[Request] = None) -> ServiceT:
        assert self.service_class is not None, f"{type(self).__name__} has no service_class set"
        request = request if request is not None else getattr(self, "request", None)
        return cast(ServiceT, self.service_class.from_request(request))
