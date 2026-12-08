from typing import Any, ClassVar, Generic, Optional, TypeVar, cast

from rest_framework.request import Request

from core.policies.base import Policy, RecordT
from core.policies.utils import current_user

PolicyT = TypeVar("PolicyT", bound=Policy)


class PolicyMixin(Generic[PolicyT, RecordT]):
    """
    Gives a view or a service `get_policy(...)` for its `policy_class`.

    In a view:    self.get_policy(request, club)
    In a service: self.policy_for(club)  -> uses self.actor, cached per record
    """
    policy_class: ClassVar[Optional[type[Policy]]] = None

    def get_policy(self, request_or_actor: Any, record: RecordT) -> PolicyT:
        assert self.policy_class is not None, f"{type(self).__name__} has no policy_class set"
        # A DRF/Django request carries the user; anything else is the actor itself
        actor = current_user(request_or_actor) if hasattr(request_or_actor, "user") else request_or_actor
        return cast(PolicyT, self.policy_class(actor, record))

    def policy_for(self, record: RecordT) -> PolicyT:
        """Policy for `record` and `self.actor`, built once per record per instance."""
        cache: dict = self.__dict__.setdefault("_policy_cache", {})
        key = (type(record), getattr(record, "pk", id(record)))
        if key not in cache:
            cache[key] = self.get_policy(getattr(self, "actor", None), record)
        return cast(PolicyT, cache[key])


__all__ = ["PolicyMixin", "PolicyT", "Request"]
