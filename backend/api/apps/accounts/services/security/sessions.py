"""The signed-in devices list: one UserSession row per web session.

Rows are written at sign-in (SecurityService.record), refreshed while the
session is used (SessionActivityMiddleware -> touch), and removed on sign
out, on revoke, and whenever the Django session behind them has died
(expired, signed out elsewhere, or invalidated by a password change).
"""
from __future__ import annotations

from datetime import timedelta
from importlib import import_module
from typing import Any

from allauth.core.internal.httpkit import get_client_ip
from django.conf import settings
from django.contrib.auth import HASH_SESSION_KEY, SESSION_KEY
from django.db.models import QuerySet
from django.http import HttpRequest
from django.utils import timezone
from rest_framework.exceptions import NotFound

from core.mixins import PolicyMixin
from core.services import BaseService

from ...models import User, UserSession
from ...policies import SessionPolicy
from ...repositories import UserSessionRepository

SessionStore = import_module(settings.SESSION_ENGINE).SessionStore

#: How often a session's last_seen_at is written while it's being used.
TOUCH_INTERVAL = timedelta(minutes=5)
_TOUCH_KEY = "_session_seen_at"


def _session_is_alive(session_key: str, user: User) -> bool:
    """The Django session still exists, belongs to this user, and was made
    with the user's current password."""
    data = SessionStore(session_key=session_key).load()
    if not data or str(data.get(SESSION_KEY)) != str(user.pk):
        return False
    stored_hash = data.get(HASH_SESSION_KEY)
    return bool(stored_hash) and stored_hash == user.get_session_auth_hash()


class SessionService(PolicyMixin[SessionPolicy, UserSession], BaseService[UserSession, UserSessionRepository]):
    repository_class = UserSessionRepository
    policy_class = SessionPolicy

    def _current_key(self) -> str | None:
        session = getattr(self.http_request, "session", None)
        return session.session_key if session is not None else None

    def get_policy(self, request_or_actor: Any, record: UserSession) -> SessionPolicy:
        return SessionPolicy(self.actor, record, current_key=self._current_key())

    # ---- reading -----------------------------------------------------------

    def list(self) -> QuerySet[UserSession]:
        user = self.require_actor()
        self.prune(user)
        return self.repository.for_user(user)

    def prune(self, user: User) -> None:
        """Drop rows whose Django session is gone or no longer valid."""
        dead = [
            row.session_key
            for row in self.repository.for_user(user).filter(kind=UserSession.Kind.WEB)
            if row.session_key and not _session_is_alive(row.session_key, user)
        ]
        if dead:
            self.repository.delete_keys(user, dead)

    # ---- changes -----------------------------------------------------------

    def _end(self, row: UserSession) -> None:
        if row.session_key:
            SessionStore(session_key=row.session_key).delete()
        row.delete()

    def revoke(self, session_id: Any) -> QuerySet[UserSession]:
        user = self.require_actor()
        row = self.repository.get_for_user(user, session_id)
        if row is None:
            raise NotFound("Session not found.")
        self.authorize(self.policy_for(row).can_revoke())
        self._end(row)
        return self.list()

    def revoke_others(self) -> QuerySet[UserSession]:
        user = self.require_actor()
        current = self._current_key()
        for row in self.repository.for_user(user).exclude(session_key=current):
            self._end(row)
        return self.list()

    @classmethod
    def touch(cls, request: HttpRequest) -> None:
        """Refresh last_seen_at (and the IP) of the request's session, at
        most once per TOUCH_INTERVAL. Cheap: one session read, rarely a write."""
        session = request.session
        key = session.session_key
        if not key:
            return
        now = timezone.now()
        last = session.get(_TOUCH_KEY)
        if last is not None and now.timestamp() - float(last) < TOUCH_INTERVAL.total_seconds():
            return
        session[_TOUCH_KEY] = now.timestamp()
        UserSessionRepository().touch(key, seen_at=now, ip_address=get_client_ip(request))
