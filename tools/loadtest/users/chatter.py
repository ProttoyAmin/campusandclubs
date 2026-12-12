"""People in DMs: open chats, type, send, mark seen (REST + socket)."""
import random

import gevent
from locust import task

from client.api import ids_in

from .base import AppUser

LINES = ["hey!", "you coming?", "lol", "sent you the notes", "ok see you there", "👍", "what time?"]


class Chatter(AppUser):
    weight = 1

    def on_start(self):
        super().on_start()
        self.chats: list[str] = []

    @task(6)
    def list_chats(self):
        self.chats = ids_in(self.api.get("/realtime/chats/", name="chats: list")) or self.chats

    @task(4)
    def start_chat(self):
        body = self.api.post("/realtime/chats/start/", name="chats: start",
                             json={"participant_ids": [self.another_bot_id()], "content": random.choice(LINES)})
        chat = (body or {}).get("data", {}).get("chat", {}) if isinstance(body, dict) else {}
        if chat.get("id"):
            self.chats = [chat["id"], *self.chats][:20]

    @task(12)
    def talk(self):
        if not self.chats:
            return
        chat = random.choice(self.chats)
        body = self.api.get(f"/realtime/chats/{chat}/messages/", name="chats: messages")
        last = (ids_in(body) or [None])[0]
        self.socket.send("chat:seen", {"chat_id": chat, "message_id": last})
        self.socket.send("chat:typing", {"chat_id": chat, "is_typing": True})
        gevent.sleep(random.uniform(0.5, 2.5))  # typing
        self.socket.send("chat:typing", {"chat_id": chat, "is_typing": False})
        self.api.post(f"/realtime/chats/{chat}/messages/send/", name="chats: send",
                      json={"content": random.choice(LINES)})
