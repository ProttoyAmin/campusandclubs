"""Small DRF utilities used by the realtime views."""
from __future__ import annotations

import uuid
from typing import Optional, TypeVar

from rest_framework.request import Request

from core.policies.utils import current_user

S = TypeVar("S")


def service(cls: type[S], request: Request) -> S:
    """Build a realtime service bound to the authenticated user."""
    return cls(actor=current_user(request))  # type: ignore[call-arg]


def chat_service(request: Request):
    from apps.realtime.services import ChatService
    return service(ChatService, request)


def parse_uuid(value) -> Optional[uuid.UUID]:
    try:
        return uuid.UUID(str(value)) if value else None
    except (TypeError, ValueError):
        return None
