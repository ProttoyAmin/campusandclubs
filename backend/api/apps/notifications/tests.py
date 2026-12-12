"""Notifications: notifier rules, the REST endpoints and their realtime pushes.

The socket itself is not opened here: `NotificationPublisher._send` is
patched, and the tests assert which events would reach the user's group.
"""
from unittest.mock import patch

from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.interactions.models import Like
from apps.notifications.models import Notification
from apps.notifications.models.enums import NotificationVerb as V
from apps.notifications.services.notifier import notifier
from apps.posts.models import Post

PASSWORD = "a-Long-pass-123"
BASE = "/api/v1/notifications/"


def make_user(username: str) -> User:
    return User.objects.create_user(username, f"{username}@example.com", PASSWORD)


class NotifierTestCase(TestCase):
    def setUp(self):
        self.ana = make_user("ana")
        self.sam = make_user("sam")
        self.kim = make_user("kim")
        self.post = Post.objects.create(author=self.ana, content="hello")
        patcher = patch("apps.notifications.realtime.publisher.NotificationPublisher._send")
        self.sent = patcher.start()
        self.addCleanup(patcher.stop)

    def notify(self, **kwargs):
        with self.captureOnCommitCallbacks(execute=True):
            notifier.notify(**kwargs)

    def withdraw(self, **kwargs):
        with self.captureOnCommitCallbacks(execute=True):
            notifier.withdraw(**kwargs)

    def event_keys(self):
        return [c.args[1] for c in self.sent.call_args_list]

    def test_creates_one_notice_and_pushes_it(self):
        self.notify(recipient=self.ana, verb=V.LIKE, actor=self.sam, target=self.post)
        n = Notification.objects.get(recipient=self.ana)
        self.assertEqual(n.verb, V.LIKE)
        self.assertEqual(list(n.actors.values_list("actor_id", flat=True)), [self.sam.pk])
        self.assertIn("notification.created", self.event_keys())
        payload = self.sent.call_args.args[2]
        self.assertEqual(payload["notification"]["message"], f"{self.sam.username} liked your post")
        self.assertEqual(payload["counts"]["unread"], 1)

    def test_skips_own_actions(self):
        self.notify(recipient=self.ana, verb=V.LIKE, actor=self.ana, target=self.post)
        self.assertFalse(Notification.objects.exists())

    def test_aggregates_actors_on_one_unread_notice(self):
        self.notify(recipient=self.ana, verb=V.LIKE, actor=self.sam, target=self.post)
        self.notify(recipient=self.ana, verb=V.LIKE, actor=self.kim, target=self.post)
        self.assertEqual(Notification.objects.count(), 1)
        n = Notification.objects.get()
        self.assertEqual(n.actors.count(), 2)
        self.assertIn("notification.updated", self.event_keys())

    def test_same_actor_twice_does_not_duplicate(self):
        self.notify(recipient=self.ana, verb=V.FOLLOW_REQUEST, actor=self.sam, target=self.ana)
        self.notify(recipient=self.ana, verb=V.FOLLOW_REQUEST, actor=self.sam, target=self.ana)
        self.assertEqual(Notification.objects.count(), 1)

    def test_withdraw_removes_actor_then_notice(self):
        self.notify(recipient=self.ana, verb=V.LIKE, actor=self.sam, target=self.post)
        self.notify(recipient=self.ana, verb=V.LIKE, actor=self.kim, target=self.post)
        self.withdraw(recipient=self.ana, verb=V.LIKE, actor=self.sam, target=self.post)
        self.assertEqual(Notification.objects.get().actors.count(), 1)
        self.withdraw(recipient=self.ana, verb=V.LIKE, actor=self.kim, target=self.post)
        self.assertFalse(Notification.objects.exists())
        self.assertIn("notification.deleted", self.event_keys())

    def test_like_signal_notifies_and_unlike_withdraws(self):
        ct = ContentType.objects.get_for_model(Post)
        with self.captureOnCommitCallbacks(execute=True):
            like = Like.objects.create(user=self.sam, content_type=ct, object_id=self.post.pk)
        self.assertEqual(Notification.objects.filter(recipient=self.ana, verb=V.LIKE).count(), 1)
        with self.captureOnCommitCallbacks(execute=True):
            like.delete()
        self.assertFalse(Notification.objects.exists())

    def test_description_wins_for_club_notices(self):
        self.notify(recipient=self.ana, verb=V.CLUB_KICKED, actor=self.sam, description="You were removed from Chess.")
        payload = self.sent.call_args.args[2]
        self.assertEqual(payload["notification"]["message"], "You were removed from Chess.")


class NotificationApiTestCase(TestCase):
    def setUp(self):
        self.ana = make_user("ana")
        self.sam = make_user("sam")
        self.post = Post.objects.create(author=self.ana, content="hello")
        patcher = patch("apps.notifications.realtime.publisher.NotificationPublisher._send")
        self.sent = patcher.start()
        self.addCleanup(patcher.stop)
        with self.captureOnCommitCallbacks(execute=True):
            notifier.notify(recipient=self.ana, verb=V.LIKE, actor=self.sam, target=self.post)
            notifier.notify(recipient=self.ana, verb=V.FOLLOW_REQUEST, actor=self.sam, target=self.ana)
        self.client = APIClient()
        self.client.force_authenticate(self.ana)
        self.like = Notification.objects.get(verb=V.LIKE)

    def data(self, response):
        self.assertTrue(response.json()["success"], response.content)
        return response.json()["data"]

    def test_list_is_paginated_and_shaped(self):
        page = self.data(self.client.get(BASE))
        self.assertEqual(page["count"], 2)
        item = next(i for i in page["results"] if i["verb"] == V.LIKE)
        self.assertEqual(item["target"]["type"], "post")
        self.assertEqual(item["actors"][0]["username"], "sam")
        self.assertEqual(item["actor_count"], 1)

    def test_filters_and_follow_requests(self):
        self.assertEqual(self.data(self.client.get(BASE, {"verb": V.LIKE}))["count"], 1)
        page = self.data(self.client.get(f"{BASE}follow-requests/"))
        self.assertEqual([i["verb"] for i in page["results"]], [V.FOLLOW_REQUEST])

    def test_counts(self):
        counts = self.data(self.client.get(f"{BASE}counts/"))
        self.assertEqual(counts, {"total": 2, "unread": 2, "unseen": 2, "follow_requests": 1})

    def test_read_unread_and_push(self):
        with self.captureOnCommitCallbacks(execute=True):
            item = self.data(self.client.post(f"{BASE}{self.like.pk}/read/"))
        self.assertTrue(item["is_read"])
        self.assertTrue(item["is_seen"])
        self.assertEqual(self.sent.call_args.args[1], "notification.read")
        with self.captureOnCommitCallbacks(execute=True):
            item = self.data(self.client.post(f"{BASE}{self.like.pk}/unread/"))
        self.assertFalse(item["is_read"])

    def test_read_all_and_seen_all(self):
        with self.captureOnCommitCallbacks(execute=True):
            result = self.data(self.client.post(f"{BASE}seen-all/"))
        self.assertEqual(result["counts"]["unseen"], 0)
        self.assertEqual(result["counts"]["unread"], 2)
        with self.captureOnCommitCallbacks(execute=True):
            result = self.data(self.client.post(f"{BASE}read-all/"))
        self.assertEqual(result["updated"], 2)
        self.assertEqual(result["counts"]["unread"], 0)

    def test_delete(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.data(self.client.delete(f"{BASE}{self.like.pk}/"))
        self.assertFalse(Notification.objects.filter(pk=self.like.pk).exists())
        self.assertEqual(self.sent.call_args.args[1], "notification.deleted")

    def test_someone_elses_notification_is_404(self):
        self.client.force_authenticate(self.sam)
        self.assertEqual(self.client.post(f"{BASE}{self.like.pk}/read/").status_code, 404)
        self.assertEqual(self.client.delete(f"{BASE}{self.like.pk}/").status_code, 404)

    def test_signed_out_is_rejected(self):
        self.client.force_authenticate(None)
        self.assertIn(self.client.get(BASE).status_code, (401, 403))
