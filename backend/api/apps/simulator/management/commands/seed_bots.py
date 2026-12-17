import logging

from django.core.management.base import BaseCommand

from ...services import SeedPlan, Seeder


def _range(value: str) -> tuple[int, int]:
    lo, _, hi = value.partition("-")
    return int(lo), int(hi or lo)


class Command(BaseCommand):
    help = "Create bot users with follows, clubs, posts, replies, reposts and likes (dev only)."

    def add_arguments(self, parser):
        d = SeedPlan()
        parser.add_argument("--users", type=int, default=d.users)
        parser.add_argument("--clubs", type=int, default=d.clubs)
        parser.add_argument("--follows", type=_range, default=d.follows, help="per bot, e.g. 5-40")
        parser.add_argument("--clubs-per-user", type=_range, default=d.clubs_per_user)
        parser.add_argument("--posts", type=_range, default=d.posts_per_user, help="per bot, e.g. 0-8")
        parser.add_argument("--likes", type=_range, default=d.likes_per_user)
        parser.add_argument("--replies", type=_range, default=d.replies_per_user)
        parser.add_argument("--reposts", type=_range, default=d.reposts_per_user, help="reposts + quotes per bot")
        parser.add_argument("--days", type=int, default=d.days, help="spread posts over this many days")
        parser.add_argument("--seed", type=int, default=None, help="same seed = same world")

    def handle(self, *args, **o):
        plan = SeedPlan(
            users=o["users"], clubs=o["clubs"], follows=o["follows"], clubs_per_user=o["clubs_per_user"],
            posts_per_user=o["posts"], likes_per_user=o["likes"], replies_per_user=o["replies"],
            reposts_per_user=o["reposts"],
            days=o["days"], seed=o["seed"],
        )
        logging.getLogger("faker").setLevel(logging.WARNING)
        self.stdout.write(f"Seeding {plan.users} bots...")
        totals = Seeder(plan, log=self.stdout.write).run()
        self.stdout.write(self.style.SUCCESS(f"Done: {totals}"))
