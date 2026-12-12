"""
In-app notifications for club events (applications, moderation, removed posts).

Only the wording lives here. Creating, queuing after commit and pushing over
the socket is apps.notifications.services.notifier.
"""
from __future__ import annotations


class ClubNotifier:
    """Queue in-app notices. Pass model instances; only ids are queued."""

    @staticmethod
    def notify(recipient, verb: str, description: str, *, actor=None, target=None) -> None:
        """Club notices write their own sentence; delivery, on_commit, self-skip
        and the realtime push are the shared notifier's job."""
        from apps.notifications.services.notifier import notifier

        notifier.notify(recipient=recipient, verb=verb, actor=actor, target=target,
                        description=description, aggregate=False)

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
