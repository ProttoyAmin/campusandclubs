import uuid

from django.conf import settings
from django.db import models

from apps.clubs.models.enums import LeaveApplicationStatus


class LeaveApplication(models.Model):
    """
    A member asking to leave a club whose preferences have
    `leave_application=True`. Reviewers need `leaves.review`, can't review
    their own request and must outrank the member. Approving snapshots and
    clears the member's roles, then sets `left_at`.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    club = models.ForeignKey(
        "clubs.Club", on_delete=models.CASCADE, related_name="leave_applications"
    )
    membership = models.ForeignKey(
        "clubs.Membership", on_delete=models.CASCADE, related_name="leave_applications"
    )
    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="leave_applications"
    )
    reason = models.TextField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=LeaveApplicationStatus.choices,
        default=LeaveApplicationStatus.PENDING,
    )

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_leave_applications",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    withdrawn_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "leave_applications"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["club", "status"])]
        constraints = [
            models.UniqueConstraint(
                fields=["membership"],
                condition=models.Q(status="pending"),
                name="unique_pending_leave_per_membership",
            )
        ]
        verbose_name = "Leave Application"
        verbose_name_plural = "Leave Applications"

    def __str__(self) -> str:
        return f"{self.applicant} leaving {self.club} ({self.status})"
