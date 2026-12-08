import uuid

from django.db import models

from apps.clubs.models.enums import JoinMethod, LeaveReason


class MembershipPeriod(models.Model):
    """
    One stint of a membership: from joining to leaving.

    A Membership row is reused when someone rejoins (one row per user and
    club), so this table keeps the history: every join opens a period and
    every leave closes it with a snapshot of the roles and departments the
    member held. Render these to show what someone did in a club, even
    after their roles were cleared.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    membership = models.ForeignKey(
        "clubs.Membership", on_delete=models.CASCADE, related_name="periods"
    )

    joined_at = models.DateTimeField()
    joined_method = models.CharField(
        max_length=20, choices=JoinMethod.choices, default=JoinMethod.UNKNOWN
    )

    left_at = models.DateTimeField(null=True, blank=True)
    left_reason = models.CharField(
        max_length=20, choices=LeaveReason.choices, null=True, blank=True
    )
    leave_application = models.ForeignKey(
        "clubs.LeaveApplication",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="periods",
    )

    # Taken when the period closes:
    # [{"id", "name", "color", "is_primary", "permissions": [codename, ...]}]
    roles_snapshot = models.JSONField(default=list, blank=True)
    # [{"id", "name"}]
    departments_snapshot = models.JSONField(default=list, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "membership_periods"
        ordering = ["-joined_at"]
        indexes = [models.Index(fields=["membership", "left_at"])]
        constraints = [
            # at most one open period per membership
            models.UniqueConstraint(
                fields=["membership"],
                condition=models.Q(left_at__isnull=True),
                name="unique_open_period_per_membership",
            )
        ]
        verbose_name = "Membership Period"
        verbose_name_plural = "Membership Periods"

    def __str__(self) -> str:
        return f"{self.membership} {self.joined_at:%Y-%m-%d} → {self.left_at or 'now'}"
