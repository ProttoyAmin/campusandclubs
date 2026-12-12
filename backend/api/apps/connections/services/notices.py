"""The notifications a follow or block change sends, in one place.

Everything goes through apps.notifications' Notifier, which runs after the
transaction commits and never raises. The target is always the followed user.
"""
from __future__ import annotations

import logging

from apps.accounts.models import User

log = logging.getLogger(__name__)


def _notifier():
    try:
        from apps.notifications.services.notifier import notifier
        return notifier
    except ImportError:  # notifications app not on the Notifier yet
        log.debug("Notifier not available; skipping connection notice")
        return None


def _verbs():
    from apps.notifications.models.enums import NotificationVerb
    return NotificationVerb


def requested(requester: User, target: User) -> None:
    if n := _notifier():
        n.notify(recipient=target, verb=_verbs().FOLLOW_REQUEST, actor=requester, target=target)


def request_withdrawn(requester: User, target: User) -> None:
    """Cancelled by the requester, or rejected by the target."""
    if n := _notifier():
        n.withdraw(recipient=target, verb=_verbs().FOLLOW_REQUEST, actor=requester, target=target)


def accepted(requester: User, target: User) -> None:
    if n := _notifier():
        v = _verbs()
        n.withdraw(recipient=target, verb=v.FOLLOW_REQUEST, actor=requester, target=target)
        n.notify(recipient=requester, verb=v.FOLLOW_ACCEPT, actor=target, target=target)
        n.notify(recipient=target, verb=v.NEW_FOLLOWER, actor=requester, target=target)


def followed(follower: User, target: User) -> None:
    if n := _notifier():
        n.notify(recipient=target, verb=_verbs().NEW_FOLLOWER, actor=follower, target=target)


def unfollowed(follower: User, target: User) -> None:
    if n := _notifier():
        n.withdraw(recipient=target, verb=_verbs().NEW_FOLLOWER, actor=follower, target=target)


def ended(follower: User, target: User, *, was_pending: bool) -> None:
    """A follow or request between the two is gone, for whatever reason."""
    if was_pending:
        request_withdrawn(follower, target)
    else:
        unfollowed(follower, target)
