"""
Signed-in sessions for bots, written to a JSON file the load test reads.

Bots skip the login form: it is rate limited per IP (every bot shares
localhost) and may ask for a code. A session made here is the same thing
the login form would create, so the API and the socket accept it as-is.
"""
import json
from pathlib import Path

from django.conf import settings
from django.contrib.auth import BACKEND_SESSION_KEY, HASH_SESSION_KEY, SESSION_KEY
from django.contrib.sessions.backends.base import SessionBase
from importlib import import_module

from ..marks import bots

BACKEND = "django.contrib.auth.backends.ModelBackend"


def _store() -> type[SessionBase]:
    return import_module(settings.SESSION_ENGINE).SessionStore


def mint_sessions(count: int | None, out: Path) -> int:
    SessionStore = _store()
    rows = []
    for user in bots().order_by("username")[: count or None]:
        session = SessionStore()
        session[SESSION_KEY] = str(user.pk)
        session[BACKEND_SESSION_KEY] = BACKEND
        session[HASH_SESSION_KEY] = user.get_session_auth_hash()
        session.set_expiry(7 * 24 * 3600)
        session.create()
        rows.append({"id": str(user.pk), "username": user.username, "session": session.session_key})
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"cookie_name": settings.SESSION_COOKIE_NAME, "bots": rows}, indent=1))
    return len(rows)
