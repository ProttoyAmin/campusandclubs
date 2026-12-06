from __future__ import annotations

from django.db import models

# Permissions are declared in apps/clubs/permission_registry.py. Re-exported
# here so existing `from apps.clubs.models.permission import ...` keeps working.
from apps.clubs.permission_registry import PERMISSION_WEIGHTS, PermissionCodename  # noqa: F401


class ClubPermission(models.Model):
    """A row per registry permission, synced after every migrate. Roles link to these."""

    name = models.CharField(max_length=255)

    codename = models.CharField(
        max_length=100,
        unique=True,
        help_text="Strictly typed permission codename",
        choices=PermissionCodename.choices
    )

    weight = models.PositiveSmallIntegerField(
        default=0,
        db_index=True,
        help_text="How powerful this permission is. Synced from the permission registry after every migrate.",
    )

    class Meta:
        verbose_name = "Club Permission"
        verbose_name_plural = "Club Permissions"
        ordering = ["weight", "codename"]

    def __str__(self) -> str:
        return self.codename
