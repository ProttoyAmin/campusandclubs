"""
Rate limits for post actions (429 when hit).

- PostToggleThrottle: flipping one post's like (or repost) on and off. Each
  toggle writes a row, moves a counter and sends or withdraws a notice, so a
  click loop on one post is capped hard.
- PostActionThrottle: all likes, reposts and shares by one user, any post.
- PostWriteThrottle: new posts, replies and quotes by one user.

Rates can be changed with POST_THROTTLE_RATES = {"post_toggle": "10/min", ...}.
"""
from __future__ import annotations

from django.conf import settings
from rest_framework.throttling import SimpleRateThrottle

DEFAULT_RATES = {
    "post_toggle": "10/min",
    "post_actions": "120/min",
    "post_write": "30/min",
}


class _UserThrottle(SimpleRateThrottle):
    def get_rate(self):
        return {**DEFAULT_RATES, **getattr(settings, "POST_THROTTLE_RATES", {})}[self.scope]

    def _ident(self, request):
        user = getattr(request, "user", None)
        return str(user.pk) if user is not None and user.is_authenticated else None

    def allow_request(self, request, view):
        # Reads are never limited here; only signed-in writes.
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True
        return super().allow_request(request, view)


class PostToggleThrottle(_UserThrottle):
    scope = "post_toggle"

    def get_cache_key(self, request, view):
        ident = self._ident(request)
        if ident is None:
            return None
        post_id = view.kwargs.get("post_id")
        return f"throttle_{self.scope}_{type(view).__name__}_{ident}_{post_id}"


class PostActionThrottle(_UserThrottle):
    scope = "post_actions"

    def get_cache_key(self, request, view):
        ident = self._ident(request)
        return None if ident is None else f"throttle_{self.scope}_{ident}"


class PostWriteThrottle(_UserThrottle):
    scope = "post_write"

    def get_cache_key(self, request, view):
        ident = self._ident(request)
        return None if ident is None else f"throttle_{self.scope}_{ident}"
