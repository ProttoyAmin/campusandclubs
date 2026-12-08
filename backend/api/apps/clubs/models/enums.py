from django.db import models


class Visibility(models.TextChoices):
    PUBLIC = 'public', 'Public'
    PRIVATE = 'private', 'Private'
    SECRET = 'secret', 'Secret'


class ClubStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    PAUSED = "paused", "Paused"
    ARCHIVED = "archived", "Archived"
    SUSPENDED = "suspended", "Suspended"


class ClubAccess(models.TextChoices):
    INSTANT = "instant", "Instant"
    APPLICATION = "application", "Application Required"
    INVITE_ONLY = "invite_only", "Invite Only"


class JoinMode(models.TextChoices):
    INSTANT = "instant", "Instant"
    APPLICATION = "application", "Application Required"
    INVITE_ONLY = "invite_only", "Invite Only"


class AffiliateStatus(models.TextChoices):
    PENDING = 'pending', 'Pending'
    ACTIVE = 'active', 'Active'
    REJECTED = 'rejected', 'Rejected'
    LEFT = 'left', 'Left'
    BANNED = 'banned', 'Banned'


class MembershipScope(models.TextChoices):
    OPEN = 'open', 'Open'
    EXCLUSIVE = 'exclusive', 'Exclusive'
    INTRA = 'intra', 'Intra'


class ApplicationDecision(models.TextChoices):
    MANUAL = "manual", "Manual Review"
    AUTO_ACCEPT = "auto_accept", "Auto Accept"


class EventStatus(models.TextChoices):
    UPCOMING = "upcoming", "Upcoming"
    ONGOING = "ongoing", "Ongoing"
    COMPLETED = "completed", "Completed"
    CANCELLED = "cancelled", "Cancelled"


class InviteType(models.TextChoices):
    CLUB = "club", "Club"
    EVENT = "event", "Event"


class InviteStatus(models.TextChoices):
    ONGOING = 'ongoing', 'Ongoing'
    EXPIRED = 'expired', 'Expired'
    CANCELLED = 'cancelled', 'Cancelled'
    PAUSED = 'paused', 'Paused'


class EventAttendanceStatus(models.TextChoices):
    ATTENDING = 'attending', 'Attending'
    NOT_ATTENDING = 'not_attending', 'Not Attending'
    MAYBE = 'maybe', 'Maybe'
    NO_RESPONSE = 'no_response', 'No Response'


class JoinMethod(models.TextChoices):
    INVITE = 'invite', 'Invite'
    SELF = 'self', 'Self'
    APPLICATION = 'application', 'Application'
    UNKNOWN = 'unknown', 'Unknown'


class LeaveReason(models.TextChoices):
    """Why a membership period ended."""
    LEFT = "left", "Left"
    LEAVE_APPROVED = "leave_approved", "Leave request approved"
    REMOVED = "removed", "Removed"
    KICKED = "kicked", "Kicked"
    BANNED = "banned", "Banned"


class LeaveApplicationStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"
    WITHDRAWN = "withdrawn", "Withdrawn"


class SanctionType(models.TextChoices):
    """Moderation actions on a member (see MemberSanction).

    kick    -> removed now; may rejoin through the normal join flow or an invite.
    ban     -> removed; can't join, apply or accept invites until unbanned.
    timeout -> stays a member but can't post, comment or join events until it expires.
    """
    KICK = "kick", "Kick"
    BAN = "ban", "Ban"
    TIMEOUT = "timeout", "Timeout"
