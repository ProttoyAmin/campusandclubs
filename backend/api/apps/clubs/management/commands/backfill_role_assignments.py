"""Create the club-wide RoleAssignment for every existing Membership.roles row.

Run once after migrating to RoleAssignment; safe to run again (it only adds
what's missing):

    python manage.py backfill_role_assignments
    python manage.py backfill_role_assignments --dry-run
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.clubs.models import Membership, RoleAssignment


class Command(BaseCommand):
    help = "Copy Membership.roles into club-wide RoleAssignments (idempotent)."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Only count what would be created.")

    def handle(self, *args, dry_run: bool = False, **options):
        through = Membership.roles.through
        existing = set(RoleAssignment.objects.filter(unit__isnull=True)
                       .values_list("membership_id", "role_id"))
        missing = [
            RoleAssignment(membership_id=m, role_id=r)
            for m, r in through.objects.values_list("membership_id", "role_id").iterator()
            if (m, r) not in existing
        ]
        if dry_run:
            self.stdout.write(f"{len(missing)} club-wide assignments would be created.")
            return
        with transaction.atomic():
            RoleAssignment.objects.bulk_create(missing, ignore_conflicts=True, batch_size=1000)
        self.stdout.write(self.style.SUCCESS(f"Created {len(missing)} club-wide role assignments."))
