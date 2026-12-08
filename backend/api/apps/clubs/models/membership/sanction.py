import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.clubs.models.enums import SanctionType


class MemberSanction(models.Model):
    """
    One moderation action taken on a user in a club. Rows are never deleted,
    so the club keeps a full moderation history (e.g. "kicked 3 times").

    * kick    -> a record only. The member is removed when it's issued, and
                 can come back through the normal join flow or an invite.
    * ban     -> active until revoked (unban). No expiry. Blocks joining,
                 applying and accepting invites.
    * timeout -> active until `expires_at` or until lifted early (revoked).
                 The user stays a member but can't post, comment or join events.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    club = models.ForeignKey(
        "clubs.Club", on_delete=models.CASCADE, related_name="sanctions")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="club_sanctions")
    # The membership at the time, when the user was a member (a ban can
    # target someone who isn't in the club).
    membership = models.ForeignKey(
        "clubs.Membership", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="sanctions")

    type = models.CharField(max_length=10, choices=SanctionType.choices)
    reason = models.TextField(blank=True, default="")

    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="issued_club_sanctions")
    created_at = models.DateTimeField(auto_now_add=True)

    # Timeouts only.
    expires_at = models.DateTimeField(null=True, blank=True)

    # Unban, or a timeout lifted early.
    revoked_at = models.DateTimeField(null=True, blank=True)
    revoked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="revoked_club_sanctions")

    class Meta:
        db_table = "club_member_sanctions"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["club", "user", "type"]),
            models.Index(fields=["club", "type", "revoked_at"]),
        ]
        constraints = [
            # expires_at belongs to timeouts, and every timeout has one.
            models.CheckConstraint(
                condition=(Q(type=SanctionType.TIMEOUT, expires_at__isnull=False)
                           | (~Q(type=SanctionType.TIMEOUT) & Q(expires_at__isnull=True))),
                name="sanction_expires_only_for_timeout",
            ),
            # Kicks are one-off events; they can't be revoked.
            models.CheckConstraint(
                condition=~Q(type=SanctionType.KICK) | Q(
                    revoked_at__isnull=True),
                name="sanction_kick_not_revocable",
            ),
            models.UniqueConstraint(
                fields=["club", "user"],
                condition=Q(type=SanctionType.BAN, revoked_at__isnull=True),
                name="unique_active_ban_per_club_user",
            ),
        ]
        verbose_name = "Member Sanction"
        verbose_name_plural = "Member Sanctions"

    def __str__(self) -> str:
        return f"{self.type} {self.user} in {self.club}"

    @property
    def is_active(self) -> bool:
        if self.type == SanctionType.KICK or self.revoked_at is not None:
            return False
        if self.type == SanctionType.TIMEOUT:
            return bool(self.expires_at and self.expires_at > timezone.now())
        return True
