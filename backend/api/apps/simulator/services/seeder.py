"""
Builds a small, believable world in order: users → follows → clubs →
memberships → posts → replies → reposts/quotes → likes, then counts. Each step reports what it made.
"""
import random
import time
from dataclasses import dataclass
from typing import Callable

from faker import Faker

from .. import factories


@dataclass
class SeedPlan:
    users: int = 200
    clubs: int = 20
    follows: tuple[int, int] = (5, 40)
    clubs_per_user: tuple[int, int] = (0, 4)
    posts_per_user: tuple[int, int] = (0, 8)
    likes_per_user: tuple[int, int] = (5, 60)
    replies_per_user: tuple[int, int] = (0, 10)
    reposts_per_user: tuple[int, int] = (0, 4)
    days: int = 30
    seed: int | None = None


class Seeder:
    def __init__(self, plan: SeedPlan, log: Callable[[str], None] = print):
        self.plan = plan
        self.log = log
        if plan.seed is not None:
            random.seed(plan.seed)
            Faker.seed(plan.seed)
        self.fake = Faker()

    def _step(self, label: str, fn):
        start = time.perf_counter()
        result = fn()
        size = len(result) if isinstance(result, list) else result
        self.log(f"  {label:<12} {size:>7}   ({time.perf_counter() - start:.1f}s)")
        return result

    def run(self) -> dict:
        p, f = self.plan, self.fake
        users = self._step("users", lambda: factories.make_users(p.users, f))
        if not users:
            return {}
        follows = self._step("follows", lambda: factories.make_follows(users, p.follows))
        clubs = self._step("clubs", lambda: factories.make_clubs(users, p.clubs, f))
        members = self._step("memberships", lambda: factories.make_memberships(users, clubs, p.clubs_per_user)) if clubs else 0
        posts = self._step("posts", lambda: factories.make_posts(users, clubs, p.posts_per_user, p.days, f))
        replies = self._step("replies", lambda: factories.make_replies(users, posts, p.replies_per_user, f)) if posts else []
        reposts = self._step("reposts", lambda: factories.make_reposts(users, posts, p.reposts_per_user, f)) if posts else 0
        likes = self._step("likes", lambda: factories.make_likes(users, posts + replies, p.likes_per_user)) if posts else 0
        if posts:
            from apps.posts.services.counters import recount
            self._step("counts", lambda: recount([x.pk for x in posts + replies]))
        return {
            "users": len(users), "follows": follows, "clubs": len(clubs), "memberships": members,
            "posts": len(posts), "replies": len(replies), "reposts": reposts, "likes": likes,
        }
