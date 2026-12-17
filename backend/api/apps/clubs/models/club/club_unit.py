from django.db import models

class ClubUnit(models.Model):
    """
    A unit inside a club: a department, team, committee or branch. What the
    club calls them is `ClubPreference.unit_label`. Units nest through
    `parent` (at most UNIT_MAX_DEPTH levels), and a unit's lead is whoever
    holds a role with `unit.lead` in it (see apps/clubs/units.py).
    """
    club = models.ForeignKey(
        "clubs.Club", on_delete=models.CASCADE, related_name="units"
    )
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="children",
        help_text="The unit this one sits under; empty for a top-level unit.",
    )
    color = models.CharField(max_length=7, blank=True, default="")

    head = models.OneToOneField(
        "clubs.Membership",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="headed_unit",
        help_text="Deprecated: the lead is now a Lead role assignment in the unit "
                  "(backfill_unit_leads copies it). Removed in a later phase.",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    # Archived units are hidden and take no new members; nothing is deleted.
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "club_units"
        constraints = [
            models.UniqueConstraint(
                fields=["club", "name"], name="unique_unit_name_per_club"
            )
        ]
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.club.name})"