"""
The one way to create or take back a notification.

    from apps.notifications.services.notifier import notifier

    notifier.notify(recipient=post.author, verb=NotificationVerb.LIKE, actor=user, target=post)
    notifier.withdraw(recipient=post.author, verb=NotificationVerb.LIKE, actor=user, target=post)

Rules every caller gets for free:
* runs after the surrounding transaction commits (nothing for rolled-back work);
* never raises into the caller (a failure is logged; the request still succeeds);
* no notice about your own action, to nobody, or from an unavailable account;
* aggregation: for verbs the registry marks `aggregate` (or `aggregate=True`),
  a new actor joins the recipient's unread notice for the same verb + target
  ("Ana and 3 others liked your post") and it moves back to the top;
* a repeat of the same actor + verb + target refreshes the existing notice
  instead of duplicating it;
* `withdraw` removes the actor; the notice is deleted when nobody is left.

Every change is pushed to the recipient's open tabs (realtime/publisher.py).
Celery later: `_notify` / `_withdraw` only take ids and plain values.
"""
from __future__ import annotations

import logging
from typing import Any

from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)


def _ct_id(target: Any) -> int | None:
    if target is None:
        return None
    from django.contrib.contenttypes.models import ContentType

    return ContentType.objects.get_for_model(target).pk


def _skip(recipient: Any, actor: Any) -> bool:
    from apps.accounts.serializers.user.unavailable import is_unavailable

    if recipient is None or getattr(recipient, "pk", None) is None:
        return True
    if actor is None:
        return False
    if getattr(actor, "pk", None) == recipient.pk:
        return True  # never about your own action
    return is_unavailable(actor)


def _notify(*, recipient_id: Any, verb: str, actor_id: Any, ct_id: int | None,
            target_id: Any, aggregate: bool, description: str | None) -> None:
    from django.contrib.contenttypes.models import ContentType

    from apps.accounts.models import User
    from apps.notifications.models import Notification, NotificationActor
    from apps.notifications.realtime import publisher
    from apps.notifications.repositories import NotificationRepository

    repo = NotificationRepository()
    recipient = User.objects.filter(pk=recipient_id).first()
    if recipient is None:
        return
    target_ct = ContentType.objects.get_for_id(ct_id) if ct_id else None
    target_key = None if target_id is None else str(target_id)
    now = timezone.now()

    with transaction.atomic():
        existing = None
        if actor_id is not None:
            # Same actor, same verb, same target: refresh instead of duplicating.
            existing = repo.find_with_actor(recipient_id=recipient_id, verb=verb, target_ct=target_ct,
                                            target_id=target_key, actor_id=actor_id).first()
        if existing is None and aggregate:
            existing = repo.find_open(recipient_id=recipient_id, verb=verb, target_ct=target_ct, target_id=target_key)

        if existing is not None:
            if actor_id is not None:
                actor_row, created = NotificationActor.objects.get_or_create(
                    notification=existing, actor_id=actor_id)
                if not created:
                    # Re-sort this actor to the front ("Ana" is the newest).
                    NotificationActor.objects.filter(pk=actor_row.pk).update(created_at=now)
            Notification.objects.filter(pk=existing.pk).update(
                updated_at=now, is_seen=False, seen_at=None, is_read=False, read_at=None,
                **({"description": description} if description else {}),
            )
            publisher.updated(recipient, existing.pk)
            return

        notification = Notification.objects.create(
            recipient=recipient, verb=verb, description=description or None,
            target_ct=target_ct, target_id=target_key, updated_at=now,
        )
        if actor_id is not None:
            NotificationActor.objects.create(notification=notification, actor_id=actor_id)
        publisher.created(recipient, notification.pk)


def _withdraw(*, recipient_id: Any, verb: str, actor_id: Any, ct_id: int | None, target_id: Any) -> None:
    from django.contrib.contenttypes.models import ContentType

    from apps.accounts.models import User
    from apps.notifications.models import NotificationActor
    from apps.notifications.realtime import publisher
    from apps.notifications.repositories import NotificationRepository

    repo = NotificationRepository()
    target_ct = ContentType.objects.get_for_id(ct_id) if ct_id else None
    target_key = None if target_id is None else str(target_id)

    with transaction.atomic():
        for notification in repo.find_with_actor(recipient_id=recipient_id, verb=verb, target_ct=target_ct,
                                                 target_id=target_key, actor_id=actor_id):
            if actor_id is not None:
                NotificationActor.objects.filter(notification=notification, actor_id=actor_id).delete()
            if actor_id is None or not NotificationActor.objects.filter(notification=notification).exists():
                pk = notification.pk
                notification.delete()
                publisher.deleted(recipient_id, pk)
            else:
                recipient = User.objects.filter(pk=recipient_id).first()
                if recipient is not None:
                    publisher.updated(recipient, notification.pk)


def _safely(fn, **kwargs: Any) -> None:
    def run() -> None:
        try:
            fn(**kwargs)
        except Exception:
            logger.exception("Notification %s failed for %s", fn.__name__, kwargs)

    transaction.on_commit(run)


class Notifier:
    def notify(self, *, recipient: Any, verb: str, actor: Any = None, target: Any = None,
               aggregate: bool | None = None, description: str | None = None) -> None:
        from apps.notifications.services.verbs import spec_for

        try:
            if _skip(recipient, actor):
                return
            _safely(
                _notify,
                recipient_id=recipient.pk,
                verb=str(verb),
                actor_id=getattr(actor, "pk", None),
                ct_id=_ct_id(target),
                target_id=getattr(target, "pk", None),
                aggregate=spec_for(str(verb)).aggregate if aggregate is None else aggregate,
                description=description,
            )
        except Exception:
            logger.exception("Could not queue %s notification", verb)

    def withdraw(self, *, recipient: Any, verb: str, actor: Any = None, target: Any = None) -> None:
        try:
            if recipient is None or getattr(recipient, "pk", None) is None:
                return
            _safely(
                _withdraw,
                recipient_id=recipient.pk,
                verb=str(verb),
                actor_id=getattr(actor, "pk", None),
                ct_id=_ct_id(target),
                target_id=getattr(target, "pk", None),
            )
        except Exception:
            logger.exception("Could not queue %s withdrawal", verb)


notifier = Notifier()
