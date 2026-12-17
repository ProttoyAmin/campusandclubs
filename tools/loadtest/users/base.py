"""
What every simulated user does: take a bot, open the app (me, counts,
first feed page), keep the socket open, and remember ids it has seen so
later actions (like, comment, open a profile) use real objects.
"""
import random

from locust import HttpUser, between

from client import Api, AppSocket, BotPool
from client.api import ids_in, unwrap

_pool: BotPool | None = None


def pool() -> BotPool:
    global _pool
    if _pool is None:
        _pool = BotPool()
    return _pool


class AppUser(HttpUser):
    abstract = True
    wait_time = between(1, 5)  # a person reading between actions

    def on_start(self):
        self.bot = pool().take()
        self.api = Api(self.client, pool().cookie_name, self.bot.session)
        self.posts: list[str] = []
        self.clubs: list[str] = []
        self.users: list[dict] = []
        self.socket = AppSocket(self.environment, self.host, pool().cookie_name, self.bot.session)
        self.open_app()

    def on_stop(self):
        self.socket.close()

    # ---- what opening the app does ------------------------------------

    def open_app(self):
        self.api.get("/accounts/me/", name="me")
        self.api.get("/notifications/counts/", name="notifications: counts")
        self.api.get("/realtime/chats/unread/", name="chats: unread")
        self.socket.connect()
        self.read_feed()

    # ---- shared actions ------------------------------------------------

    def read_feed(self, page: int = 1, source: str = "feed"):
        body = self.api.get("/posts/feed/", name="posts: feed", params={"page": page})
        self.remember_posts(body)
        self.saw(ids_in(body)[:8], source)

    def saw(self, post_ids: list[str], source: str = "feed"):
        """What the browser sends for posts that stayed on screen (post:view)."""
        if post_ids:
            self.socket.send("post:view", {"items": [{"id": pid, "source": source} for pid in post_ids]})

    def remember_posts(self, body):
        found = ids_in(body)
        if found:
            self.posts = (found + self.posts)[:100]
        for item in unwrap(body) or []:
            author = item.get("author") if isinstance(item, dict) else None
            if isinstance(author, dict) and author.get("username"):
                self.users = ([author] + self.users)[:100]

    def a_post(self) -> str | None:
        return random.choice(self.posts) if self.posts else None

    def a_user(self) -> dict | None:
        others = [u for u in self.users if u.get("id") != self.bot.id]
        return random.choice(others) if others else None

    def another_bot_id(self) -> str:
        ids = pool().ids()
        choice = random.choice(ids)
        return choice if choice != self.bot.id or len(ids) == 1 else random.choice(ids)
