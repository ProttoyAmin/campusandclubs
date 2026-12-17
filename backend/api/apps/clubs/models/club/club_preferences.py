from django.db import models

from apps.clubs.models.enums import ApplicationDecision
from .club import Club

class ClubPreference(models.Model):
    club = models.OneToOneField(
        Club,
        on_delete=models.CASCADE,
        related_name="preferences",
    )

    # --- Joining (Settings > Joining, with Club.privacy/scope/access) ---
    # These apply while the club joins by application:
    application_decision = models.CharField(
        max_length=20,
        choices=ApplicationDecision.choices,
        default=ApplicationDecision.MANUAL,
    )
    allow_reapplication = models.BooleanField(default=True)
    # Approved applications go through an interview first (the Interviews module)
    requires_interview = models.BooleanField(default=False)
    # Leaving: members ask to leave and reviewers decide (the Leave requests module)
    leave_application = models.BooleanField(default=False)

    # --- Features (Settings > Modules, see apps/clubs/modules.py) ---
    units_enabled = models.BooleanField(
        default=False,
        help_text="Units (departments, teams), unit roles and unit permissions.",
    )
    unit_label = models.CharField(
        max_length=32,
        default="Departments",
        help_text='What the club calls its units, e.g. "Departments" or "Teams".',
    )

    # --- Notifications ---
    notify_on_new_member = models.BooleanField(default=True)
    notify_on_new_application = models.BooleanField(default=True)
    notify_on_event_reminder = models.BooleanField(default=True)
    # add more here as needed, e.g.:
    # notify_on_new_post = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Club Preference"
        verbose_name_plural = "Club Preferences"
        db_table = "club_preferences"

    def __str__(self) -> str:
        return f"{self.club.slug} preferences"