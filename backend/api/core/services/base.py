from abc import ABC
from typing import TYPE_CHECKING, Any, ClassVar, Generic, Optional, TypeVar, cast

from django.contrib.auth.models import AnonymousUser
from django.db.models import Model
from rest_framework.exceptions import NotAuthenticated, PermissionDenied

from apps.accounts.models import User
from core.repositories.base import BaseRepository

if TYPE_CHECKING:
    from rest_framework.request import Request

T = TypeVar("T", bound=Model)
RepoT = TypeVar("RepoT", bound=BaseRepository)
ServiceSelf = TypeVar("ServiceSelf", bound="BaseService")


class BaseService(Generic[T, RepoT], ABC):
    """
    Service layer base: owns use cases, authorization and side effects.

    Build it with `Service.from_request(request)` (what `get_service()` does),
    which sets both `self.request` and `self.actor` (= request.user). `Service(actor=user)` still works for code that has
    no request (tasks, signals, tests).

    Authorization: call `self.authorize(decision)` with a policy Decision. It
    raises DRF's PermissionDenied, which the API exception handler renders,
    so views never inspect decisions themselves.
    """
    repository_class: ClassVar[Optional[type[BaseRepository]]] = None
    request: "Optional[Request]" = None

    def __init__(
        self,
        actor: Optional[User] = None,
        repository: Optional[RepoT] = None
    ) -> None:
        self.actor = actor
        self.repository: RepoT = repository if repository is not None else self._default_repository()

    @classmethod
    def from_request(cls: type[ServiceSelf], request: "Optional[Request]", **kwargs: Any) -> ServiceSelf:
        """A service bound to `request`; `actor` is `request.user` (as before,
        AnonymousUser on public endpoints)."""
        service = cls(actor=getattr(request, "user", None), **kwargs)
        service.request = request
        return service

    @property
    def http_request(self) -> Any:
        """The plain Django HttpRequest behind `self.request` (allauth's
        flows want that one, not DRF's Request)."""
        return getattr(self.request, "_request", self.request)

    def _default_repository(self) -> RepoT:
        assert self.repository_class is not None, (
            f"{self.__class__.__name__} must set repository_class or receive a repository instance"
        )
        return cast(RepoT, self.repository_class())

    def get_repository(self) -> RepoT:
        return self.repository

    @property
    def user(self) -> User | AnonymousUser:
        return self.actor if self.actor else AnonymousUser()

    # ---- authorization -------------------------------------------------

    def require_actor(self) -> User:
        """The signed-in user, or a 401."""
        if self.actor is None or not getattr(self.actor, "is_authenticated", False):
            raise NotAuthenticated()
        return cast(User, self.actor)

    def authorize(self, decision: Any, default_reason: str = "You don't have permission to do this.") -> None:
        """Raise a 403 unless the policy decision allows the action."""
        if not getattr(decision, "allowed", False):
            reason = getattr(decision, "reason", None)
            # e.g. LeaveDecision carries {code, message}
            if isinstance(reason, dict):
                raise PermissionDenied(detail=reason.get("message") or default_reason,
                                       code=reason.get("code") or "permission_denied")
            raise PermissionDenied(detail=reason or default_reason)
