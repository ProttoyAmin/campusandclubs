"""
Club modules: the parts of a club that are on or off.

Only one is a feature you switch on its own (Settings > Modules):

    units           units (departments, teams), unit roles, unit permissions

The others follow the club's joining settings (Settings > Joining):

    applications    on while the club joins by application, and while
                    applications from before a switch are still waiting
    interviews      applications are on and `requires_interview` is set
    leave_requests  `leave_application` is set

A module that is off never deletes data: its permissions grant nothing, the
role editor hides them and its endpoints refuse, so turning it back on
restores everything.

A preset is only the starting set picked at creation (see PRESETS); it isn't
stored.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from apps.clubs.models.enums import ClubPreset, ClubAccess
from apps.clubs.permission_registry import Module, PermissionCodename as P

#: Feature modules switched on their own: Module -> ClubPreference field
FEATURE_FIELDS: dict[str, str] = {
    Module.UNITS: "units_enabled",
}


def preferences_of(club):
    """The club's preferences row, created with defaults if it is missing."""
    from apps.clubs.models import ClubPreference
    try:
        return club.preferences
    except ClubPreference.DoesNotExist:
        prefs, _ = ClubPreference.objects.get_or_create(club=club)
        return prefs


def _has_waiting_applications(club) -> bool:
    from apps.clubs.models import MembershipApplication
    from apps.clubs.models.membership.form.enums import ApplicationStatus
    return MembershipApplication.objects.filter(
        club=club,
        status__in=[ApplicationStatus.PENDING, ApplicationStatus.INTERVIEW_SCHEDULED],
    ).exists()


def enabled_modules(club) -> frozenset[str]:
    """The club's modules that are on. Cached on the club instance."""
    cached = getattr(club, "_enabled_modules", None)
    if cached is not None:
        return cached
    prefs = preferences_of(club)
    modules = {str(m) for m, f in FEATURE_FIELDS.items() if getattr(prefs, f)}
    if club.access == ClubAccess.APPLICATION or _has_waiting_applications(club):
        modules.add(str(Module.APPLICATIONS))
        if prefs.requires_interview:
            modules.add(str(Module.INTERVIEWS))
    if prefs.leave_application:
        modules.add(str(Module.LEAVE_REQUESTS))
    club._enabled_modules = frozenset(modules)
    return club._enabled_modules


def forget_modules(club) -> None:
    club.__dict__.pop("_enabled_modules", None)


def is_enabled(club, module: str) -> bool:
    return str(module) in enabled_modules(club)


@dataclass(frozen=True)
class SeedRole:
    name: str
    color: str
    permissions: tuple[str, ...]
    #: RoleScope value: "club" or "unit"
    scope: str = "club"


@dataclass(frozen=True)
class Preset:
    #: Feature modules switched on (only Units for now)
    modules: frozenset[str]
    unit_label: str = "Departments"
    #: Joining defaults; they apply when the club joins by application
    requires_interview: bool = False
    leave_application: bool = False
    #: Roles created next to the owner's Admin role and @everyone
    roles: tuple[SeedRole, ...] = field(default_factory=tuple)


PRESETS: dict[str, Preset] = {
    ClubPreset.SIMPLE: Preset(modules=frozenset()),
    ClubPreset.UNIVERSITY: Preset(
        modules=frozenset({Module.UNITS}),
        unit_label="Departments",
        requires_interview=True,
        leave_application=True,
        roles=(
            SeedRole("Moderator", "#3B82F6", (
                P.POSTS_MANAGE, P.EVENTS_MANAGE, P.INVITES_MANAGE,
                P.APPLICATIONS_REVIEW, P.LEAVES_REVIEW, P.MEMBERS_KICK)),
            SeedRole("Lead", "#F59E0B", (P.UNIT_LEAD,), scope="unit"),
            SeedRole("Executive", "#10B981", (
                P.POSTS_CREATE, P.EVENTS_CREATE, P.EMAILS_SEND), scope="unit"),
        ),
    ),
    ClubPreset.ORGANIZATION: Preset(
        modules=frozenset({Module.UNITS}),
        unit_label="Teams",
        roles=(
            SeedRole("Manager", "#3B82F6", (
                P.POSTS_MANAGE, P.EVENTS_MANAGE, P.INVITES_MANAGE,
                P.MEMBERS_MANAGE)),
            SeedRole("Lead", "#F59E0B", (P.UNIT_LEAD,), scope="unit"),
        ),
    ),
}


def module_state(club) -> dict:
    """The club's modules as the API returns them. Only the feature modules
    can be switched; the rest are shown so pages can hide themselves."""
    prefs = preferences_of(club)
    on = enabled_modules(club)
    return {
        "unit_label": prefs.unit_label,
        "modules": {str(m): str(m) in on for m in Module},
        "switchable": [str(m) for m in FEATURE_FIELDS],
    }
