"""Send core.ping through Redis and wait for a worker to answer.

    python manage.py celery_ping
    python manage.py celery_ping --message "from my laptop" --timeout 20

Exits with an error if Redis can't be reached or no worker answers in time.
"""
import time

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Check that Celery's broker (Redis) and at least one worker are running."

    def add_arguments(self, parser):
        parser.add_argument("--message", default="hello from manage.py")
        parser.add_argument("--timeout", type=float, default=10)

    def handle(self, *args, message, timeout, **options):
        from celery.exceptions import TimeoutError as CeleryTimeout

        from core.celery import app, ping

        self.stdout.write(f"Broker: {_redact(settings.CELERY_BROKER_URL)}")

        try:
            with app.connection_for_write() as conn:
                conn.ensure_connection(max_retries=1)
        except Exception as error:
            raise CommandError(f"Can't reach the broker: {error}. Is Redis running?")
        self.stdout.write(self.style.SUCCESS("Broker reachable."))

        started = time.monotonic()
        result = ping.delay(message)
        self.stdout.write(f"Queued task {result.id}, waiting up to {timeout:g}s for a worker...")
        try:
            reply = result.get(timeout=timeout)
        except CeleryTimeout:
            raise CommandError(
                "No worker picked it up. Start one with: "
                "celery -A core worker -l info  (on Windows add --pool=solo)"
            )
        elapsed = (time.monotonic() - started) * 1000
        self.stdout.write(self.style.SUCCESS(f"Worker answered in {elapsed:.0f} ms: {reply}"))


def _redact(url: str) -> str:
    """Hide the password in redis://:password@host URLs."""
    if "@" not in url:
        return url
    scheme, rest = url.split("://", 1)
    return f"{scheme}://***@{rest.split('@', 1)[1]}"
