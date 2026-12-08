from apps.clubs.models import Invite
from apps.clubs.models.enums import InviteStatus
import datetime
from apps.clubs.models.event import Event
from apps.accounts.models import User
from apps.clubs.models import Club, Role
from dataclasses import dataclass
from typing import TypedDict, Literal


class InviteAttrs(TypedDict):
    invite_type: Literal['club', 'event']
    club_id: str
    event_id: str | None
    message: str | None
    expires_at: datetime.datetime | None
    role_id: str | None
    expires_in: int | None
    max_uses: int | None


@dataclass(frozen=True)
class InviteDTO:
    invite_type: Literal['club', 'event']
    club: Club
    event: Event | None
    message: str | None
    created_by: User
    expires_at: datetime.datetime | None
    status: InviteStatus
    code: str
    role: "Role | None" = None
    max_uses: int | None = None
    max_age: int | None = None


@dataclass(frozen=True)
class InviteUsageDTO:
    invite: Invite
    user: User
    ip_address: str
    user_agent: str
    used_at: datetime.datetime
