from django.db import models
from django.conf import settings

import uuid
from .enums import ApplicationStatus


class MembershipApplication(models.Model):
    """One user's submission to join a club. Not a Membership yet."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    club = models.ForeignKey(
        "clubs.Club", on_delete=models.CASCADE, related_name="applications"
    )
    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="club_applications"
    )
    form = models.ForeignKey("taxonomy.Form", on_delete=models.SET_NULL, null=True, blank=True, related_name="application_forms")
    submission = models.OneToOneField(
        "taxonomy.FormSubmission",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="membership_application",
        help_text="Filled-in questionnaire when the club requires one.",
    )
    status = models.CharField(
        max_length=20, choices=ApplicationStatus.choices, default=ApplicationStatus.PENDING
    )
    message = models.TextField(
        null=True,
        blank=True,
        help_text="Optional note from the applicant, especially useful when the club has no form.",
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_applications",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    rejected_at = models.DateTimeField(null=True, blank=True)
    withdrawn_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["club", "status"])]
        constraints = [
            # one open (pending or interview) application per user per club at a time
            models.UniqueConstraint(
                fields=["club", "applicant"],
                condition=models.Q(status__in=["pending", "interview_scheduled"]),
                name="unique_open_application_per_club",
            )
        ]
        verbose_name = "Membership Application"
        verbose_name_plural = "Membership Applications"
