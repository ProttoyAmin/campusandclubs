"""Who holds which role, and where.

A role assignment says "this member holds this role, club-wide or in this
unit". `unit` is null for a club-wide grant, which is what every grant was
before units existed.

Club-wide assignments mirror `Membership.roles` (see apps/clubs/signals.py):
anything that adds or removes a role through `membership.roles` keeps them in
step, so older code keeps working while it moves over to assignments.
"""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import Q


class RoleScope(models.TextChoices):
    """Where a role may be granted."""
    CLUB = "club", "Club-wide"
    UNIT = "unit", "Inside a unit"
    ANY = "any", "Club-wide or inside a unit"


class RoleAssignment(models.Model):
    membership = models.ForeignKey(
        "clubs.Membership", on_delete=models.CASCADE, related_name="role_assignments")
    role = models.ForeignKey(
        "clubs.Role", on_delete=models.CASCADE, related_name="assignments")
    #: The unit the grant applies in; null = the whole club.
    unit = models.ForeignKey(
        "clubs.ClubUnit", on_delete=models.CASCADE, null=True, blank=True,
        related_name="role_assignments")
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="+")
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "club_role_assignments"
        constraints = [
            # Postgres treats nulls as distinct, so club-wide and unit grants
            # each need their own uniqueness rule.
            models.UniqueConstraint(
                fields=["membership", "role"], condition=Q(unit__isnull=True),
                name="unique_club_wide_role_assignment"),
            models.UniqueConstraint(
                fields=["membership", "role", "unit"], condition=Q(unit__isnull=False),
                name="unique_unit_role_assignment"),
        ]
        indexes = [models.Index(fields=["membership", "unit"])]

    @property
    def is_club_wide(self) -> bool:
        return self.unit_id is None

    def __str__(self) -> str:
        where = "club-wide" if self.unit_id is None else f"in unit {self.unit_id}"
        return f"{self.membership_id} holds {self.role_id} {where}"
