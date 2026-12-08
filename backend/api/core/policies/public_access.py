"""
What logged-out visitors can do, in one place.

Anonymous visitors (and crawlers building link previews) can READ:

    GET /clubs/<slug|pk>/              club page            public clubs in full,
                                                            private clubs as the preview,
                                                            secret clubs 404
    GET /clubs/<pk>/posts/             club posts           public clubs only
    GET /accounts/users/user/<name>/   user profile         public profiles in full,
                                                            private profiles as the preview
    GET /accounts/users/<id>/posts/    user posts           public profiles only
    GET /posts/<id>/                   one post             if its club / author is visible
    GET /posts/<id>/comments/          its comments         same rule as the post
    GET /posts/<id>/likes/             who liked it         same rule as the post
    GET /clubs/trending/               trending clubs       (already open)

Everything else needs a login: every write (join, apply, follow, like,
comment, post, edit), feeds, search, members, settings, notifications.

How to open something new to visitors:
  1. Use `PublicReadOnly` (or `PublicRead` for read-only views) instead of
     `IsAuthenticated` on the view.
  2. Make sure the service/policy decides visibility with an anonymous actor
     (`BaseService.user` is AnonymousUser; policies treat it as "not a member,
     not a follower").
  3. Serializer fields about the viewer (is_member, is_liked, ...) read the
     viewer with `viewer_from(context)` and return False/None for visitors.
  4. Add the endpoint to the list above.

Anything visitors should see *instead of* member data (counts, an "about
the app" blurb, ...) belongs in the serializer branch where
`viewer_from(...)` is None, so it never leaks into member responses.
"""
from __future__ import annotations

from typing import Any, Optional

from rest_framework.permissions import SAFE_METHODS, BasePermission


class PublicReadOnly(BasePermission):
    """Reads (GET/HEAD/OPTIONS) are open to everyone, writes need a login.
    Visibility (private/secret clubs, private profiles) is still decided by
    the service and policy, not here."""

    def has_permission(self, request, view) -> bool:  # type: ignore[override]
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated)


# Read-only views use the same class; the alias just reads better there.
PublicRead = PublicReadOnly


def viewer_from(context: dict[str, Any] | None) -> Optional[Any]:
    """The signed-in user behind a serializer context, or None for visitors."""
    request = (context or {}).get("request")
    user = getattr(request, "user", None)
    if user is None or not getattr(user, "is_authenticated", False):
        return None
    return user


class HideFromVisitorsMixin:
    """Serializer mixin: drop `visitor_hidden_fields` when nobody is signed in.

    Put it before the DRF base class. A serializer that overrides
    `to_representation` itself should call `self.strip_for_visitors(data)`.
    """

    visitor_hidden_fields: tuple[str, ...] = ()

    def strip_for_visitors(self, data: dict[str, Any]) -> dict[str, Any]:
        if viewer_from(getattr(self, "context", None)) is None:
            for name in self.visitor_hidden_fields:
                data.pop(name, None)
        return data

    def to_representation(self, instance: Any) -> Any:
        return self.strip_for_visitors(super().to_representation(instance))  # type: ignore[misc]


__all__ = ["PublicReadOnly", "PublicRead", "HideFromVisitorsMixin", "viewer_from"]
