from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from ...services import mint_sessions

# tools/loadtest/.bot-sessions.json (gitignored)
DEFAULT_OUT = Path(settings.BASE_DIR).parents[1] / "tools" / "loadtest" / ".bot-sessions.json"


class Command(BaseCommand):
    help = "Write signed-in sessions for bots to a file the load test reads."

    def add_arguments(self, parser):
        parser.add_argument("--count", type=int, default=None, help="how many bots (default: all)")
        parser.add_argument("--out", type=Path, default=DEFAULT_OUT)

    def handle(self, *args, **o):
        n = mint_sessions(o["count"], o["out"])
        self.stdout.write(self.style.SUCCESS(f"Wrote {n} bot sessions to {o['out']}"))
