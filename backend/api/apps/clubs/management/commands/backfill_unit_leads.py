"""
Turn each unit's old `head` into a Lead assignment (run once after the
units migration, after backfill_club_modules). Idempotent.

For every unit with a head who is still an active member:
    - make sure the head is in the unit
    - give them the club's "Lead" unit role there (created if missing)

`ClubUnit.head` is left as it is; it is dropped in a later release.

    python manage.py backfill_unit_leads [--dry-run]
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.clubs import units as unit_rules
from apps.clubs.models import ClubUnit, UnitMembership, RoleAssignment


class Command(BaseCommand):
    help = "Copy each unit's head into a Lead unit-role assignment."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Report what would change and change nothing.")

    def handle(self, *args, dry_run: bool = False, **options):
        added_links = leads = skipped = 0
        with transaction.atomic():
            units = (ClubUnit.objects.filter(head__isnull=False)
                     .select_related("club", "head"))
            for unit in units:
                head = unit.head
                if head.left_at is not None or head.club_id != unit.club_id:
                    skipped += 1
                    continue
                _, created = UnitMembership.objects.get_or_create(membership=head, unit=unit)
                added_links += int(created)
                role = unit_rules.lead_role_for(unit.club)
                _, created = RoleAssignment.objects.get_or_create(membership=head, role=role, unit=unit)
                leads += int(created)
            if dry_run:
                transaction.set_rollback(True)

        prefix = "[dry run] " if dry_run else ""
        self.stdout.write(self.style.SUCCESS(
            f"{prefix}{leads} lead assignment(s), {added_links} unit link(s) added; "
            f"{skipped} head(s) skipped (left the club)."))
