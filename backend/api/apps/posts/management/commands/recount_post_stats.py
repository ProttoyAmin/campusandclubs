from django.core.management.base import BaseCommand

from apps.posts.services.counters import recount


class Command(BaseCommand):
    help = "Rebuild PostStats (replies, quotes, reposts, likes, shares, views) from source rows."

    def add_arguments(self, parser):
        parser.add_argument("post_ids", nargs="*", help="Only these posts (default: all).")

    def handle(self, *args, post_ids, **options):
        n = recount(post_ids or None)
        self.stdout.write(self.style.SUCCESS(f"Recounted {n} posts."))
