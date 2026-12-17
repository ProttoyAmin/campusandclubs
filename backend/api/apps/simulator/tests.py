import json
import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.clubs.models import Club
from apps.posts.models import Post

from .marks import bots
from .services import SeedPlan, Seeder, mint_sessions, wipe


class SimulatorTestCase(TestCase):
    def seed(self):
        plan = SeedPlan(users=12, clubs=3, follows=(2, 5), posts_per_user=(1, 2), likes_per_user=(1, 3),
                        replies_per_user=(0, 2), reposts_per_user=(0, 2), seed=7)
        return Seeder(plan, log=lambda _: None).run()

    def test_seed_makes_a_world(self):
        totals = self.seed()
        self.assertEqual(totals["users"], 12)
        self.assertEqual(totals["clubs"], 3)
        self.assertGreater(totals["posts"], 0)
        self.assertEqual(bots().count(), 12)
        self.assertTrue(all(c.memberships.exists() for c in Club.objects.all()))

    def test_seeding_twice_adds_new_bots(self):
        self.seed()
        self.seed()
        self.assertEqual(bots().count(), 24)

    def test_sessions_sign_bots_in(self):
        self.seed()
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "s.json"
            self.assertEqual(mint_sessions(2, out), 2)
            data = json.loads(out.read_text())
        bot = data["bots"][0]
        self.client.cookies[data["cookie_name"]] = bot["session"]
        res = self.client.get("/api/v1/accounts/me/")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body.get("data", body)["username"], bot["username"])

    def test_wipe_removes_only_bots(self):
        human = get_user_model().objects.create_user(username="human", email="h@example.com", password="x")
        Post.objects.create(author=human, content="mine")
        self.seed()
        wipe()
        self.assertEqual(bots().count(), 0)
        self.assertEqual(Club.objects.count(), 0)
        self.assertEqual(list(Post.objects.values_list("author__username", flat=True)), ["human"])
