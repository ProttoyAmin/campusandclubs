"""
The single place club permissions are declared.

Every permission is `resource.action`. Each resource has a short action
ladder instead of full CRUD:

    create  -> make new things
    manage  -> see everything for that resource in club config, and edit,
               revoke or delete anyone's items, plus its settings

A higher step *implies* the lower ones (`invites.manage` also counts as
`invites.create`), so code only ever checks the one permission it needs.

Ranking: each permission has a weight inside its tier's range. Tiers never
overlap, so any Governance permission outranks any People permission, which
outranks any Content permission. Inside a resource, `manage` > `create`.

To add a permission: add a member to `PermissionCodename`, add a
`PermissionDef` to `REGISTRY`, then run `migrate` (post_migrate syncs the
`ClubPermission` table from here). Nothing else needs editing.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Iterable

from django.db import models


class Tier(Enum):
    """(label, lowest weight, highest weight). Ranges must not overlap."""
    CONTENT = ("Content", 10, 39)
    PEOPLE = ("People", 40, 79)
    GOVERNANCE = ("Governance", 80, 120)

    @property
    def label(self) -> str:
        return self.value[0]

    @property
    def low(self) -> int:
        return self.value[1]

    @property
    def high(self) -> int:
        return self.value[2]


class PermissionCodename(models.TextChoices):
    # Content
    POSTS_CREATE = "posts.create", "Create posts"
    EVENTS_CREATE = "events.create", "Create events"
    POSTS_MANAGE = "posts.manage", "Manage posts"
    EVENTS_MANAGE = "events.manage", "Manage events"
    FORMS_MANAGE = "forms.manage", "Manage application forms"

    # People
    INVITES_CREATE = "invites.create", "Create invites"
    INVITES_MANAGE = "invites.manage", "Manage invites"
    APPLICATIONS_REVIEW = "applications.review", "Review applications"
    LEAVES_REVIEW = "leaves.review", "Review leave requests"
    EMAILS_SEND = "emails.send", "Send emails"
    MEMBERS_KICK = "members.kick", "Kick and time out members"
    MEMBERS_BAN = "members.ban", "Ban members"
    MEMBERS_MANAGE = "members.manage", "Manage members"

    # Governance
    ROLES_ASSIGN = "roles.assign", "Assign roles"
    ROLES_MANAGE = "roles.manage", "Manage roles"
    CLUB_SETTINGS = "club.settings", "Manage club settings"
    CLUB_ADMIN = "club.admin", "Administrator"


P = PermissionCodename


@dataclass(frozen=True)
class PermissionDef:
    codename: PermissionCodename
    tier: Tier
    weight: int
    description: str
    implies: tuple[PermissionCodename, ...] = ()
    #: Granted to a club's @everyone role when the club is created
    everyone_default: bool = False

    @property
    def resource(self) -> str:
        return self.codename.value.split(".", 1)[0]

    @property
    def action(self) -> str:
        return self.codename.value.split(".", 1)[1]

    @property
    def label(self) -> str:
        return self.codename.label


REGISTRY: dict[str, PermissionDef] = {
    d.codename.value: d
    for d in [
        # ---- Content -----------------------------------------------------
        PermissionDef(P.POSTS_CREATE, Tier.CONTENT, 10,
                      "Post in the club.", everyone_default=True),
        PermissionDef(P.EVENTS_CREATE, Tier.CONTENT, 14,
                      "Create club events."),
        PermissionDef(P.POSTS_MANAGE, Tier.CONTENT, 20,
                      "Edit, pin or delete anyone's posts.", implies=(P.POSTS_CREATE,)),
        PermissionDef(P.EVENTS_MANAGE, Tier.CONTENT, 24,
                      "Edit, cancel or delete any event.", implies=(P.EVENTS_CREATE,)),
        PermissionDef(P.FORMS_MANAGE, Tier.CONTENT, 30,
                      "Create and edit the club's application forms."),

        # ---- People ------------------------------------------------------
        PermissionDef(P.INVITES_CREATE, Tier.PEOPLE, 40,
                      "Create invite links. Can't see, pause or revoke invites."),
        PermissionDef(P.INVITES_MANAGE, Tier.PEOPLE, 50,
                      "See all invites in club config, pause, revoke or delete them.",
                      implies=(P.INVITES_CREATE,)),
        PermissionDef(P.APPLICATIONS_REVIEW, Tier.PEOPLE, 55,
                      "See, approve and reject membership applications."),
        PermissionDef(P.EMAILS_SEND, Tier.PEOPLE, 58,
                      "Email club members and see the emails the club sent. "
                      "Doesn't allow kicking, banning or timeouts."),
        PermissionDef(P.LEAVES_REVIEW, Tier.PEOPLE, 60,
                      "See, approve and reject leave requests from members who rank below you."),
        PermissionDef(P.MEMBERS_KICK, Tier.PEOPLE, 65,
                      "Kick or time out members who rank below you."),
        PermissionDef(P.MEMBERS_BAN, Tier.PEOPLE, 68,
                      "Ban members who rank below you, and unban people.",
                      implies=(P.MEMBERS_KICK,)),
        PermissionDef(P.MEMBERS_MANAGE, Tier.PEOPLE, 70,
                      "Manage members below you: departments, kicking, banning, emailing and more.",
                      implies=(P.MEMBERS_BAN, P.EMAILS_SEND)),

        # ---- Governance --------------------------------------------------
        PermissionDef(P.ROLES_ASSIGN, Tier.GOVERNANCE, 80,
                      "Give or take away roles that rank below yours."),
        PermissionDef(P.ROLES_MANAGE, Tier.GOVERNANCE, 90,
                      "Create, edit and delete roles below yours.", implies=(P.ROLES_ASSIGN,)),
        PermissionDef(P.CLUB_SETTINGS, Tier.GOVERNANCE, 100,
                      "Change the club's info, privacy, access and media."),
        PermissionDef(P.CLUB_ADMIN, Tier.GOVERNANCE, 120,
                      "Every permission. Still can't act on roles at or above their own.",
                      implies=tuple(P)),
    ]
}

#: Kept for callers that only need numbers
PERMISSION_WEIGHTS: dict[str, int] = {c: d.weight for c, d in REGISTRY.items()}

#: Old codename -> new codename (used by the 0007 data migration)
LEGACY_CODENAMES: dict[str, str] = {
    "create_applications": P.APPLICATIONS_REVIEW,
    "create_invites": P.INVITES_CREATE,
    "create_event": P.EVENTS_CREATE,
    "create_forms": P.FORMS_MANAGE,
    "manage_posts": P.POSTS_MANAGE,
    "manage_invites": P.INVITES_MANAGE,
    "manage_events": P.EVENTS_MANAGE,
    "manage_applications": P.APPLICATIONS_REVIEW,
    "manage_settings": P.CLUB_SETTINGS,
    "manage_members": P.MEMBERS_MANAGE,
    "manage_roles": P.ROLES_MANAGE,
    "manage_club": P.CLUB_ADMIN,
}


def _closure(codename: str, seen: set[str] | None = None) -> set[str]:
    seen = seen if seen is not None else set()
    if codename in seen:
        return seen
    seen.add(codename)
    definition = REGISTRY.get(codename)
    for implied in definition.implies if definition else ():
        _closure(str(implied), seen)
    return seen


#: codename -> itself plus everything it implies (transitively)
IMPLIED: dict[str, frozenset[str]] = {
    c: frozenset(_closure(c)) for c in REGISTRY}


def expand(codenames: Iterable[str]) -> frozenset[str]:
    """Granted codenames plus everything they imply. Unknown codenames are dropped."""
    result: set[str] = set()
    for codename in codenames:
        result |= IMPLIED.get(str(codename), frozenset())
    return frozenset(result)


def everyone_defaults() -> list[str]:
    return [c for c, d in REGISTRY.items() if d.everyone_default]


def grouped() -> list[dict]:
    """Registry as UI groups: tier -> resources -> permissions (lightest first)."""
    groups: list[dict] = []
    for tier in Tier:
        defs = sorted((d for d in REGISTRY.values()
                      if d.tier is tier), key=lambda d: d.weight)
        groups.append({
            "tier": tier.name.lower(),
            "label": tier.label,
            "permissions": [
                {
                    "codename": d.codename.value,
                    "label": d.label,
                    "description": d.description,
                    "resource": d.resource,
                    "action": d.action,
                    "weight": d.weight,
                    "implies": sorted(IMPLIED[d.codename.value] - {d.codename.value}),
                }
                for d in defs
            ],
        })
    return groups


def _validate() -> None:
    assert set(REGISTRY) == set(
        PermissionCodename.values), "Every codename needs exactly one PermissionDef"
    weights = [d.weight for d in REGISTRY.values()]
    assert len(weights) == len(
        set(weights)), "Permission weights must be unique"
    for d in REGISTRY.values():
        assert d.tier.low <= d.weight <= d.tier.high, f"{d.codename} weight is outside {d.tier.name}"
    tiers = sorted(Tier, key=lambda t: t.low)
    for lower, upper in zip(tiers, tiers[1:]):
        assert lower.high < upper.low, "Tier ranges must not overlap"
    for old, new in LEGACY_CODENAMES.items():
        assert str(new) in REGISTRY, f"Legacy {old} maps to unknown {new}"


_validate()
