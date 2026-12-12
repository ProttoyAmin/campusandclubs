"""Send a test email through the normal EmailService pipeline.

    python manage.py send_test_email you@example.com
    python manage.py send_test_email you@example.com --async   # force Celery
    python manage.py send_test_email you@example.com --sync    # force inline

Without a flag it follows settings.EMAIL_SEND_ASYNC. With Celery on, watch the
worker terminal: send_email_task runs first, then send_email_chunk_task.
The delivery strategy (console / resend / smtp) is EMAIL_DELIVERY_STRATEGY.
"""
from django.conf import settings
from django.core.management.base import BaseCommand
from django.test.utils import override_settings

from apps.communications.emails import ClubAnnouncementEmail
from apps.communications.services.email.email_service import EmailService, Recipient


class Command(BaseCommand):
    help = "Send a test email to check delivery and (optionally) the Celery path."

    def add_arguments(self, parser):
        parser.add_argument("to", help="Recipient address")
        mode = parser.add_mutually_exclusive_group()
        mode.add_argument("--async", dest="mode", action="store_const", const=True)
        mode.add_argument("--sync", dest="mode", action="store_const", const=False)

    def handle(self, *args, to, mode, **options):
        send_async = settings.EMAIL_SEND_ASYNC if mode is None else mode
        content = ClubAnnouncementEmail(
            club_name="Campus & Clubs",
            club_link=getattr(settings, "FRONTEND_URL", "http://localhost:3000"),
            title="Test email",
            message="If you can read this, email delivery works.",
            sender_name="manage.py",
        )
        with override_settings(EMAIL_SEND_ASYNC=send_async):
            email = EmailService().send(content, [Recipient(address=to)])

        how = "queued for the Celery worker" if send_async else "sent inline"
        self.stdout.write(self.style.SUCCESS(
            f"Email {email.id} {how} via '{settings.EMAIL_DELIVERY_STRATEGY}'."))
        if send_async:
            self.stdout.write("Check the worker terminal for send_email_task / send_email_chunk_task.")
