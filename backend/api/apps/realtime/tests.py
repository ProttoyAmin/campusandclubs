"""Chat info actions: rename, clear history, delete for me / for everyone, media filter."""
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.realtime.dtos import GroupChatCreateDTO
from apps.realtime.models import Chat, ChatParticipant, Message
from apps.realtime.services import ChatService

PASSWORD = "a-Long-pass-123"
BASE = "/api/v1/realtime/chats/"


def make_user(username: str) -> User:
    return User.objects.create_user(username, f"{username}@example.com", PASSWORD)


class ChatInfoActionTests(TestCase):
    def setUp(self):
        self.owner = make_user("owner")
        self.member = make_user("member")
        self.chat = ChatService(actor=self.owner).create_group(
            GroupChatCreateDTO(name="Group", participant_ids=[self.member.id])
        )

    def client_for(self, user: User) -> APIClient:
        client = APIClient()
        client.force_authenticate(user)
        return client

    def say(self, user: User, text: str, kind: str = "text") -> Message:
        msg = Message.objects.create(chat=self.chat, sender=user, content=text, kind=kind)
        Chat.objects.filter(pk=self.chat.pk).update(last_message_at=msg.created_at)
        return msg

    def test_any_member_can_rename_and_clear_the_name(self):
        res = self.client_for(self.member).patch(f"{BASE}{self.chat.id}/", {"name": "  New name "}, format="json")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.json()["name"], "New name")
        res = self.client_for(self.member).patch(f"{BASE}{self.chat.id}/", {"name": ""}, format="json")
        self.assertIsNone(res.json()["name"])

    def test_outsider_cannot_rename(self):
        res = self.client_for(make_user("outsider")).patch(f"{BASE}{self.chat.id}/", {"name": "x"}, format="json")
        self.assertIn(res.status_code, (403, 404))

    def test_clear_keeps_chat_in_inbox_but_hides_history(self):
        self.say(self.owner, "old")
        client = self.client_for(self.member)
        self.assertEqual(client.post(f"{BASE}{self.chat.id}/clear/").status_code, 200)
        inbox = client.get(BASE).json()
        ids = [c["id"] for c in (inbox["data"] if isinstance(inbox, dict) else inbox)]
        self.assertIn(str(self.chat.id), ids)
        msgs = client.get(f"{BASE}{self.chat.id}/messages/").json()["data"]
        self.assertEqual(msgs, [])

    def test_delete_for_me_hides_from_inbox(self):
        self.say(self.owner, "old")
        client = self.client_for(self.member)
        self.assertEqual(client.delete(f"{BASE}{self.chat.id}/").status_code, 204)
        inbox = client.get(BASE).json()
        ids = [c["id"] for c in (inbox["data"] if isinstance(inbox, dict) else inbox)]
        self.assertNotIn(str(self.chat.id), ids)
        self.assertTrue(Chat.objects.filter(pk=self.chat.pk).exists())

    def test_only_group_admin_deletes_for_everyone(self):
        res = self.client_for(self.member).delete(f"{BASE}{self.chat.id}/?everyone=true")
        self.assertEqual(res.status_code, 403)
        res = self.client_for(self.owner).delete(f"{BASE}{self.chat.id}/?everyone=true")
        self.assertEqual(res.status_code, 204)
        self.assertFalse(Chat.objects.filter(pk=self.chat.pk).exists())
        self.assertFalse(ChatParticipant.objects.filter(chat_id=self.chat.pk).exists())

    def test_media_filter(self):
        self.say(self.owner, "text")
        media = self.say(self.owner, "", kind="media")
        msgs = self.client_for(self.member).get(f"{BASE}{self.chat.id}/messages/?kind=media").json()["data"]
        self.assertEqual([m["id"] for m in msgs], [str(media.id)])
