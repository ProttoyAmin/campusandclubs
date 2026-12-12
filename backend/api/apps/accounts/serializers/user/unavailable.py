"""Disabled and deleted accounts, as other people see them.

Both look the same from outside: "Unavailable account", with no id,
username, avatar or link. Whether the person disabled their account (and may
come back) or deleted it is nobody else's business.

* A disabled user still has a row; `deactivated_at` is set.
* A deleted user is gone; the FK on shared content (chat messages, club posts,
  club events) was set to NULL.
"""
from __future__ import annotations

from typing import Any

from rest_framework import serializers

UNAVAILABLE_NAME = "Unavailable account"


def is_unavailable(user: Any) -> bool:
    """True for a deleted (None) or disabled user."""
    return user is None or getattr(user, "deactivated_at", None) is not None


def placeholder_for(fields: Any) -> dict[str, Any]:
    """A placeholder with the same keys as a real user payload."""
    out: dict[str, Any] = {}
    for name in fields:
        if name == "name":
            out[name] = UNAVAILABLE_NAME
        elif name == "is_unavailable":
            out[name] = True
        elif name.startswith(("is_", "has_", "can_")):
            out[name] = False
        else:
            out[name] = None
    return out


def author_fields(user: Any, *, avatar: Any = None) -> dict[str, Any]:
    """The hand-built {id, username, name, avatar, is_unavailable} that older
    views put in comment/like payloads."""
    if is_unavailable(user):
        return placeholder_for(("id", "username", "name", "avatar", "is_unavailable"))
    return {
        "id": user.id,
        "username": user.username,
        "name": user.name,
        "avatar": avatar if avatar is not None else user.avatar,
        "is_unavailable": False,
    }


class UnavailableUserMixin:
    """For a serializer of a User: disabled users come out as the placeholder.

    A *deleted* user is None, which DRF renders as null for a nested field;
    use `serialize_user()` in method fields where the FK may be NULL so the
    client always gets an object.
    """

    def to_representation(self, instance: Any) -> dict[str, Any]:
        if is_unavailable(instance):
            return placeholder_for(self.fields.keys())
        data = super().to_representation(instance)  # type: ignore[misc]
        if "is_unavailable" in self.fields:
            data["is_unavailable"] = False
        return data


def serialize_user(serializer_class: type[serializers.Serializer], user: Any,
                   context: dict[str, Any] | None = None) -> dict[str, Any]:
    """`serializer_class(user).data`, or the placeholder when the user is gone."""
    serializer = serializer_class(user, context=context or {})
    if user is None:
        return placeholder_for(serializer.fields.keys())
    return serializer.data
