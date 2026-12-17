"""
Set each club's modules from what it already uses (run once after the
migration that adds the module fields). Idempotent.

    Applications  on (clubs already use them; the field defaults to on)
    Units         on for clubs that have departments
    Preset        "custom" (the field default) for clubs created before presets

    python manage.py backfill_club_modules [--dry-run]
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.clubs.models import Club, ClubUnit, ClubPreference


class Command(BaseCommand):
    help = "Turn on Units for clubs that have departments, and create missing preferences."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Report what would change and change nothing.")

    def handle(self, *args, dry_run: bool = False, **options):
        with_units = set(ClubUnit.objects.values_list("club_id", flat=True).distinct())
        created = turned_on = 0

        with transaction.atomic():
            for club in Club.objects.all().only("pk"):
                prefs = ClubPreference.objects.filter(club=club).first()
                if prefs is None:
                    created += 1
                    if not dry_run:
                        prefs = ClubPreference.objects.create(club=club)
                if club.pk in with_units and (prefs is None or not prefs.units_enabled):
                    turned_on += 1
                    if not dry_run:
                        prefs.units_enabled = True
                        prefs.save(update_fields=["units_enabled", "updated_at"])
            if dry_run:
                transaction.set_rollback(True)

        prefix = "[dry run] " if dry_run else ""
        self.stdout.write(self.style.SUCCESS(
            f"{prefix}Preferences created: {created}. Units turned on: {turned_on}."))
