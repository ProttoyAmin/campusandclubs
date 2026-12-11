"""URLs for the accounts app, mounted at ``/api/v1/accounts/``.

Split by audience so each file stays small:

* ``auth``      – signing in and out, sign up, codes, password reset, providers.
                  Everything an anonymous visitor (or the mobile app) calls.
* ``account``   – the signed-in user's own account under ``me/``: profile,
                  emails, password, sessions, preferences, connected providers.
* ``discovery`` – looking up *other* users: profiles, lists, search, posts.

Paths are unchanged from the old single ``urls.py``, so clients keep working.
"""
from django.urls import URLPattern, URLResolver

from .account import urlpatterns as account_urlpatterns
from .auth import urlpatterns as auth_urlpatterns
from .discovery import urlpatterns as discovery_urlpatterns

app_name = "accounts"

urlpatterns: list[URLPattern | URLResolver] = [
    *auth_urlpatterns,
    *account_urlpatterns,
    *discovery_urlpatterns,
]
