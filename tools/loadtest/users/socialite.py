"""Active people: post, reply, quote, repost, like, follow, join clubs."""
import random

from locust import task

from client.api import ids_in

from .base import AppUser

PHRASES = [
    "This is great!", "Totally agree.", "Who's going this weekend?", "Nice one 👏",
    "Interesting take, tell me more.", "Saving this for later.", "Same here.",
]


class Socialite(AppUser):
    weight = 3

    @task(20)
    def scroll_feed(self):
        self.read_feed(page=random.choice([1, 1, 2]))

    @task(12)
    def like(self):
        post = self.a_post()
        if post:
            self.api.post(f"/posts/{post}/like/", name="posts: like")

    @task(6)
    def reply(self):
        post = self.a_post()
        if post:
            # 403 when the post limits replies (club members, mentioned...): not a failure.
            self.api.post(f"/posts/{post}/replies/", name="posts: reply",
                          json={"content": random.choice(PHRASES)})

    @task(3)
    def repost_or_undo(self):
        post = self.a_post()
        if post:
            if random.random() < 0.7:
                self.api.post(f"/posts/{post}/repost/", name="posts: repost")
            else:
                self.api.delete(f"/posts/{post}/repost/", name="posts: unrepost")

    @task(1)
    def quote(self):
        post = self.a_post()
        if post:
            self.api.post(f"/posts/{post}/quote/", name="posts: quote", json={"content": random.choice(PHRASES)})

    @task(3)
    def write_post(self):
        body = self.api.post("/posts/", name="posts: create",
                             json={"content": f"{random.choice(PHRASES)} #{random.randint(1, 9999)}"})
        self.remember_posts([body.get("data", body)] if isinstance(body, dict) else None)

    @task(4)
    def follow_or_unfollow(self):
        target = self.another_bot_id()
        if random.random() < 0.7:
            self.api.post(f"/connections/users/{target}/follow/", name="connections: follow")
        else:
            self.api.delete(f"/connections/users/{target}/follow/", name="connections: unfollow")

    @task(2)
    def handle_requests(self):
        body = self.api.get("/connections/requests/", name="connections: requests")
        if ids_in(body) and random.random() < 0.5:
            self.api.post("/connections/requests/accept-all/", name="connections: accept-all")

    @task(2)
    def join_club(self):
        if not self.clubs:
            self.clubs = ids_in(self.api.get("/clubs/", name="clubs: list"))
        if self.clubs:
            self.api.post(f"/clubs/{random.choice(self.clubs)}/join/", name="clubs: join")

    @task(3)
    def notifications(self):
        self.api.get("/notifications/", name="notifications: list")
        self.api.post("/notifications/read-all/", name="notifications: read-all")
