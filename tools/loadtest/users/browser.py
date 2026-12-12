"""Most people: scroll, open things, rarely write."""
import random

from locust import task

from client.api import ids_in

from .base import AppUser

POST_CT = "posts.post"


class Browser(AppUser):
    weight = 6

    @task(30)
    def scroll_feed(self):
        self.read_feed(page=random.choice([1, 1, 1, 2, 2, 3]))

    @task(8)
    def trending(self):
        self.remember_posts(self.api.get("/posts/trending/", name="posts: trending"))

    @task(8)
    def open_post(self):
        post = self.a_post()
        if post:
            self.api.get(f"/posts/{post}/", name="posts: detail")
            self.api.get(f"/posts/{post}/comments/", name="posts: comments")

    @task(6)
    def open_profile(self):
        user = self.a_user()
        if user:
            self.api.get(f"/accounts/users/user/{user['username']}/", name="profile: detail")
            self.api.get(f"/connections/users/{user['id']}/relationship/", name="profile: relationship")
            self.remember_posts(self.api.get(f"/accounts/users/{user['id']}/posts/", name="profile: posts"))

    @task(5)
    def browse_clubs(self):
        body = self.api.get("/clubs/", name="clubs: list")
        self.clubs = ids_in(body) or self.clubs
        if self.clubs:
            club = random.choice(self.clubs)
            self.api.get(f"/clubs/{club}/", name="clubs: detail")
            self.remember_posts(self.api.get(f"/clubs/{club}/posts/", name="clubs: posts"))

    @task(4)
    def notifications(self):
        self.api.get("/notifications/", name="notifications: list")
        self.api.post("/notifications/seen-all/", name="notifications: seen-all")

    @task(5)
    def like(self):
        post = self.a_post()
        if post:
            self.api.post("/activities/likes/toggle/", name="activities: like",
                          json={"content_type": POST_CT, "object_id": post})
