"""
In-app notifications for club events (applications, moderation, removed posts).

Every notice is queued with `transaction.on_commit`, so nothing is sent for
work that later rolls back, and a delivery failure is logged instead of
breaking the request that caused it.

Celery later: `_deliver` only takes ids and plain values, so it can become a
`@shared_task` and `_queue` can call `.delay(...)` instead of running it inline.
"""
from __future__ import annotations

import logging
from typing import Any
from uuid import UUID

from django.db import transaction

logger = logging.getLogger(__name__)


def _deliver(
    *,
    recipient_id: Any,
    verb: str,
    description: str,
    actor_id: Any | None,
    target_ct_id: int | None,
    target_id: UUID | None,
) -> None:
    from apps.accounts.models import User
    from apps.notifications.models import Notification, NotificationActor, NotificationDelivery
    from apps.notifications.models.enums import NotificationChannel, NotificationStatus

    try:
        notification = Notification.objects.create(
            recipient_id=recipient_id,
            verb=verb,
            description=description,
            target_ct_id=target_ct_id,
            target_id=target_id,
        )
        actor = None
        if actor_id is not None:
            actor = User.objects.filter(pk=actor_id).first()
            if actor is not None:
                NotificationActor.objects.create(notification=notification, actor=actor)
        NotificationDelivery.objects.create(
            notification=notification,
            channel=NotificationChannel.IN_APP,
            status=NotificationStatus.DELIVERED,
        )
    except Exception:
        logger.exception("Could not create %s notification for user %s", verb, recipient_id)
        return

    try:
        from apps.accounts.serializers.user.profile import UserMinimalSerializer
        from apps.realtime.broadcast import broadcast_to_user_sync
        from apps.realtime.events import ChannelsHandler

        broadcast_to_user_sync(
            user_id=recipient_id,
            event_type=ChannelsHandler.NOTIFICATION_CREATED,
            data={
                "id": notification.id,
                "verb": verb,
                "content": description,
                "actor": UserMinimalSerializer(actor).data if actor else None,
                "created_at": notification.created_at.isoformat(),
            },
        )
    except Exception:
        # The row exists; the user sees it on the next fetch.
        logger.warning("Websocket push failed for notification %s", notification.id, exc_info=True)


class ClubNotifier:
    """Queue in-app notices. Pass model instances; only ids are queued."""

    @staticmethod
    def notify(recipient, verb: str, description: str, *, actor=None, target=None) -> None:
        from django.contrib.contenttypes.models import ContentType

        if recipient is None:
            return
        if actor is not None and getattr(actor, "pk", None) == recipient.pk:
            return  # never notify people about their own actions

        payload = {
            "recipient_id": recipient.pk,
            "verb": str(verb),
            "description": description,
            "actor_id": getattr(actor, "pk", None),
            "target_ct_id": ContentType.objects.get_for_model(target).pk if target is not None else None,
            "target_id": getattr(target, "pk", None),
        }
        transaction.on_commit(lambda: _deliver(**payload))

    # ---- Applications ----------------------------------------------------

    @classmethod
    def application_approved(cls, application, reviewer=None) -> None:
        from apps.notifications.models.enums import NotificationVerb
        club = application.club
        text = (f"Your application to {club.name} was accepted. Welcome!"
                if reviewer else f"You're in! {club.name} accepted your application automatically.")
        cls.notify(application.applicant, NotificationVerb.CLUB_JOIN_ACCEPT, text, actor=reviewer, target=club)

    @classmethod
    def application_rejected(cls, application, reviewer=None) -> None:
        from apps.notifications.models.enums import NotificationVerb
        cls.notify(application.applicant, NotificationVerb.CLUB_JOIN_REJECT,
                   f"Your application to {application.club.name} was not accepted.",
                   actor=reviewer, target=application.club)

    @classmethod
    def interview_scheduled(cls, application, reviewer=None) -> None:
        from apps.notifications.models.enums import NotificationVerb
        cls.notify(application.applicant, NotificationVerb.CLUB_INTERVIEW_SCHEDULED,
                   f"{application.club.name} moved your application to the interview stage.",
                   actor=reviewer, target=application.club)

    # ---- Posts -----------------------------------------------------------

    @classmethod
    def post_removed(cls, post, moderator, reason: str) -> None:
        from apps.notifications.models.enums import NotificationVerb
        club_name = post.club.name if post.club_id else "the club"
        cls.notify(post.author, NotificationVerb.CLUB_POST_REMOVED,
                   f"Your post in {club_name} was removed by a moderator. Reason: {reason}",
                   actor=moderator, target=post)

    # ---- Moderation ------------------------------------------------------

    @classmethod
    def sanctioned(cls, sanction) -> None:
        from apps.clubs.models.enums import SanctionType
        from apps.notifications.models.enums import NotificationVerb
        club = sanction.club
        reason = f" Reason: {sanction.reason}" if sanction.reason else ""
        if sanction.type == SanctionType.KICK:
            verb, text = NotificationVerb.CLUB_KICKED, f"You were removed from {club.name}.{reason}"
        elif sanction.type == SanctionType.BAN:
            verb, text = NotificationVerb.CLUB_BANNED, f"You were banned from {club.name}.{reason}"
        else:
            until = sanction.expires_at.strftime("%Y-%m-%d %H:%M UTC")
            verb, text = NotificationVerb.CLUB_TIMED_OUT, f"You were timed out in {club.name} until {until}.{reason}"
        cls.notify(sanction.user, verb, text, actor=sanction.issued_by, target=club)

    @classmethod
    def sanction_revoked(cls, sanction) -> None:
        from apps.clubs.models.enums import SanctionType
        from apps.notifications.models.enums import NotificationVerb
        club = sanction.club
        if sanction.type == SanctionType.BAN:
            verb, text = NotificationVerb.CLUB_UNBANNED, f"Your ban from {club.name} was lifted."
        else:
            verb, text = NotificationVerb.CLUB_TIMEOUT_LIFTED, f"Your timeout in {club.name} was lifted."
        cls.notify(sanction.user, verb, text, actor=sanction.revoked_by, target=club)
