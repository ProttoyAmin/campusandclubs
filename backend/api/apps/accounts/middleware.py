"""Keeps the devices list fresh: see SessionService.touch."""
from __future__ import annotations

import logging
from typing import Callable

from django.http import HttpRequest, HttpResponse

logger = logging.getLogger(__name__)


class SessionActivityMiddleware:
    """After each request by a signed-in web session, refresh that session's
    last_seen_at (at most every few minutes). Goes after
    AuthenticationMiddleware and SessionMiddleware."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        response = self.get_response(request)
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated and hasattr(request, "session"):
            try:
                from .services.security import SessionService
                SessionService.touch(request)
            except Exception:  # never fail a request over bookkeeping
                logger.exception("Could not update session activity")
        return response
