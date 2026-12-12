from django.core.management.base import BaseCommand

from ...marks import bots
from ...services import wipe


class Command(BaseCommand):
    help = "Delete every bot user and everything they made."

    def add_arguments(self, parser):
        parser.add_argument("--yes", action="store_true", help="skip the confirmation prompt")

    def handle(self, *args, **o):
        count = bots().count()
        if not count:
            self.stdout.write("No bots to delete.")
            return
        if not o["yes"] and input(f"Delete {count} bots and everything they made? [y/N] ").lower() != "y":
            self.stdout.write("Cancelled.")
            return
        self.stdout.write(self.style.SUCCESS(f"Deleted: {wipe()}"))
