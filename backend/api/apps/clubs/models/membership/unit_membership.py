# apps/clubs/models/membership/unit_membership.py
from django.db import models


class UnitMembership(models.Model):
    """A member's place in a unit (department, team...)."""
    membership = models.ForeignKey(
        "clubs.Membership", on_delete=models.CASCADE, related_name="unit_memberships"
    )
    unit = models.ForeignKey(
        "clubs.ClubUnit", on_delete=models.CASCADE, related_name="member_links"
    )
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "unit_memberships"
        constraints = [
            models.UniqueConstraint(
                fields=["membership", "unit"], name="unique_unit_membership"
            )
        ]