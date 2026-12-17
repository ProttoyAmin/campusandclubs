"""
Verb registry: everything that differs per notification verb, in one table.

    action     the sentence after the actor's name ("liked your post")
    aggregate  True -> a new actor joins the recipient's unread notice for the
               same verb + target instead of creating a new row
    fallback   text when there is no actor and no description

Club notices write their own sentence (`description`), so they only need a
fallback. A verb missing here still works: it shows its description or the
generic fallback.
"""
from __future__ import annotations

from dataclasses import dataclass

from apps.notifications.models.enums import NotificationVerb as V


@dataclass(frozen=True)
class VerbSpec:
    action: str = ""
    aggregate: bool = False
    fallback: str = "You have a new notification"


REGISTRY: dict[str, VerbSpec] = {
    # ---- posts and interactions --------------------------------------
    V.POST: VerbSpec("shared a new post"),
    V.LIKE: VerbSpec("liked your post", aggregate=True),
    V.POST_LIKE: VerbSpec("liked your post", aggregate=True),
    V.COMMENT: VerbSpec("commented on your post", aggregate=True),
    V.REPLY: VerbSpec("replied to your comment", aggregate=True),
    V.MENTION: VerbSpec("mentioned you"),
    V.SHARE: VerbSpec("shared your post", aggregate=True),
    V.REPOST: VerbSpec("reposted your post", aggregate=True),
    V.QUOTE: VerbSpec("quoted your post"),
    # ---- connections -------------------------------------------------
    V.FOLLOW_REQUEST: VerbSpec("requested to follow you"),
    V.FOLLOW_ACCEPT: VerbSpec("accepted your follow request"),
    V.NEW_FOLLOWER: VerbSpec("started following you", aggregate=True),
    # ---- clubs (description carries the sentence) --------------------
    V.CLUB_JOIN_REQUEST: VerbSpec("asked to join your club"),
    V.CLUB_JOIN_ACCEPT: VerbSpec(fallback="Your club application was accepted"),
    V.CLUB_JOIN_REJECT: VerbSpec(fallback="Your club application was not accepted"),
    V.CLUB_INVITE: VerbSpec("invited you to a club"),
    V.CLUB_INVITE_ACCEPT: VerbSpec("accepted your club invite"),
    V.CLUB_INVITE_REJECT: VerbSpec("declined your club invite"),
    V.CLUB_INTERVIEW_SCHEDULED: VerbSpec(fallback="Your application moved to the interview stage"),
    V.CLUB_POST_REMOVED: VerbSpec(fallback="A moderator removed your post"),
    V.CLUB_KICKED: VerbSpec(fallback="You were removed from a club"),
    V.CLUB_BANNED: VerbSpec(fallback="You were banned from a club"),
    V.CLUB_UNBANNED: VerbSpec(fallback="Your club ban was lifted"),
    V.CLUB_TIMED_OUT: VerbSpec(fallback="You were timed out in a club"),
    V.CLUB_TIMEOUT_LIFTED: VerbSpec(fallback="Your club timeout was lifted"),
}

_DEFAULT = VerbSpec()


def spec_for(verb: str) -> VerbSpec:
    return REGISTRY.get(verb, _DEFAULT)


def actor_label(actor) -> str:
    from apps.accounts.serializers.user.unavailable import UNAVAILABLE_NAME, is_unavailable

    if is_unavailable(actor):
        return UNAVAILABLE_NAME
    return actor.name or actor.username


def render_message(verb: str, description: str | None, actors: list, actor_count: int) -> str:
    """The sentence shown for a notification.

    A caller-written description wins (club notices). Otherwise:
    "Ana liked your post", "Ana and Sam ...", "Ana and 3 others ...".
    """
    if description:
        return description
    spec = spec_for(verb)
    if not actors or not spec.action:
        return spec.fallback
    first = actor_label(actors[0])
    if actor_count <= 1:
        who = first
    elif actor_count == 2 and len(actors) > 1:
        who = f"{first} and {actor_label(actors[1])}"
    else:
        others = actor_count - 1
        who = f"{first} and {others} other{'s' if others > 1 else ''}"
    return f"{who} {spec.action}"
