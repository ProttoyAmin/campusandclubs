"""Posts as threads: replies, quotes, reposts, likes, shares, views, feed."""
from datetime import datetime, timezone as dt_timezone
from unittest.mock import patch

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.clubs.dtos.club_create import ClubCreateDTO
from apps.clubs.models.enums import JoinMethod, ClubAccess, MembershipScope, Visibility
from apps.clubs.services.club.club_service import ClubService
from apps.connections.models import Block, Follow
from apps.notifications.models import Notification
from apps.notifications.models.enums import NotificationVerb as V
from apps.posts.models import Post, PostKind, PostShare, PostStats, PostViewDaily, ReplyPolicy
from apps.posts.services import PostService
from apps.posts.services.like_service import LikeService
from apps.posts.services.counters import recount
from apps.posts.services.view_service import COOLDOWN, ViewRecorder

PASSWORD = "a-Long-pass-123"
BASE = "/api/v1/posts/"


def make_user(username: str, **extra) -> User:
    user = User.objects.create_user(username, f"{username}@example.com", PASSWORD)
    for k, v in extra.items():
        setattr(user, k, v)
    if extra:
        user.save()
    return user


def make_club(owner: User, privacy=Visibility.PUBLIC):
    dto = ClubCreateDTO(name=f"{owner.username} club", about="about", privacy=privacy,
                        scope=MembershipScope.OPEN, access=ClubAccess.INSTANT, origin=None,
                        departments=[], avatar=None, banner=None)
    return ClubService(actor=owner).create_club(owner, dto)


def stats(post: Post) -> PostStats:
    return PostStats.objects.get(post=post)


class PostTestCase(TestCase):
    def setUp(self):
        self.ana = make_user("ana")
        self.sam = make_user("sam")
        self.kim = make_user("kim")
        patcher = patch("apps.notifications.realtime.publisher.NotificationPublisher._send")
        patcher.start()
        self.addCleanup(patcher.stop)

    def service(self, user):
        return PostService(actor=user)

    def post_by(self, user, content="hello", **kw):
        return self.service(user).create_posts(content=content, clubs=[], **kw)[0]

    def client_for(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client


class ModelTests(PostTestCase):
    def test_new_post_has_stats(self):
        post = self.post_by(self.ana)
        self.assertEqual(stats(post).reply_count, 0)
        self.assertEqual(post.kind, PostKind.POST)


class ReplyTests(PostTestCase):
    def test_reply_joins_the_thread_and_counts(self):
        root = self.post_by(self.ana)
        with self.captureOnCommitCallbacks(execute=True):
            reply = self.service(self.sam).reply(root, content="first")
        with self.captureOnCommitCallbacks(execute=True):
            nested = self.service(self.kim).reply(reply, content="second")

        self.assertEqual((reply.root_id, reply.depth), (root.pk, 1))
        self.assertEqual((nested.root_id, nested.reply_to_id, nested.depth), (root.pk, reply.pk, 2))
        self.assertEqual(stats(root).reply_count, 1)
        self.assertEqual(stats(reply).reply_count, 1)
        self.assertTrue(Notification.objects.filter(recipient=self.ana, verb=V.COMMENT).exists())
        self.assertTrue(Notification.objects.filter(recipient=self.sam, verb=V.REPLY).exists())

    def test_mentioned_only(self):
        root = self.post_by(self.ana, content="hey @sam", reply_policy=ReplyPolicy.MENTIONED)
        self.service(self.sam).reply(root, content="hi")
        with self.assertRaises(Exception):
            self.service(self.kim).reply(root, content="me too")

    def test_following_only(self):
        root = self.post_by(self.ana, reply_policy=ReplyPolicy.FOLLOWING)
        with self.assertRaises(Exception):
            self.service(self.sam).reply(root, content="hi")
        Follow.objects.create(follower=self.ana, following=self.sam, status="accepted")
        self.service(self.sam).reply(root, content="hi")

    def test_club_posts_take_member_replies(self):
        club = make_club(self.ana)
        root = self.service(self.ana).create_posts(content="club news", clubs=[club])[0]
        self.assertEqual(root.reply_policy, ReplyPolicy.MEMBERS)
        with self.assertRaises(Exception):
            self.service(self.sam).reply(root, content="outsider")
        ClubService(actor=self.sam).admit(club, self.sam, join_method=JoinMethod.SELF)
        reply = self.service(self.sam).reply(root, content="member")
        self.assertEqual(reply.club_id, club.pk)

    def test_cannot_reply_to_a_repost(self):
        root = self.post_by(self.ana)
        repost, _ = self.service(self.sam).repost(root)
        with self.assertRaises(Exception):
            self.service(self.kim).reply(repost, content="hi")

    def test_deleting_a_reply_leaves_a_tombstone(self):
        root = self.post_by(self.ana)
        reply = self.service(self.sam).reply(root, content="first")
        self.service(self.kim).reply(reply, content="answer")
        self.service(self.sam).soft_delete(reply)
        self.assertEqual(stats(root).reply_count, 0)

        res = self.client_for(self.kim).get(f"{BASE}{root.pk}/")
        self.assertEqual(res.status_code, 200)
        first = res.json()["data"]["replies"]["results"][0]
        self.assertTrue(first["is_deleted"])
        self.assertEqual(first["content"], "")
        self.assertEqual(len(first["children"]), 1)


class RepostQuoteTests(PostTestCase):
    def test_repost_is_once_per_person(self):
        root = self.post_by(self.ana)
        first, created = self.service(self.sam).repost(root)
        again, created_again = self.service(self.sam).repost(root)
        self.assertTrue(created)
        self.assertFalse(created_again)
        self.assertEqual(first.pk, again.pk)
        self.assertEqual(stats(root).repost_count, 1)
        self.service(self.sam).unrepost(root)
        self.assertEqual(stats(root).repost_count, 0)
        self.service(self.sam).repost(root)  # can repost again after undoing
        self.assertEqual(stats(root).repost_count, 1)

    def test_private_accounts_cannot_be_reshared(self):
        self.ana.is_private = True
        self.ana.save()
        Follow.objects.create(follower=self.sam, following=self.ana, status="accepted")
        root = self.post_by(self.ana)
        with self.assertRaises(Exception):
            self.service(self.sam).repost(root)
        with self.assertRaises(Exception):
            self.service(self.sam).quote(root, content="look")
        self.service(self.ana).repost(root)  # the author may

    def test_quote_needs_text_and_counts(self):
        root = self.post_by(self.ana)
        with self.assertRaises(Exception):
            self.service(self.sam).quote(root, content=" ")
        with self.captureOnCommitCallbacks(execute=True):
            quote = self.service(self.sam).quote(root, content="look at this")
        self.assertEqual(quote.quote_of_id, root.pk)
        self.assertEqual(stats(root).quote_count, 1)
        self.assertTrue(Notification.objects.filter(recipient=self.ana, verb=V.QUOTE).exists())

    def test_reposts_vanish_with_their_post(self):
        root = self.post_by(self.ana)
        self.service(self.sam).repost(root)
        quote = self.service(self.kim).quote(root, content="hm")
        self.service(self.ana).soft_delete(root)
        self.assertFalse(PostService().list_posts().filter(kind=PostKind.REPOST).exists())
        res = self.client_for(self.kim).get(f"{BASE}{quote.pk}/")
        self.assertTrue(res.json()["data"]["post"]["quote_of"]["unavailable"])


class EndpointTests(PostTestCase):
    def test_like_toggle_and_counts(self):
        root = self.post_by(self.ana)
        client = self.client_for(self.sam)
        res = client.post(f"{BASE}{root.pk}/like/")
        self.assertEqual((res.json()["is_liked"], res.json()["like_count"]), (True, 1))
        res = client.post(f"{BASE}{root.pk}/like/")
        self.assertEqual((res.json()["is_liked"], res.json()["like_count"]), (False, 0))

    def test_repost_endpoint(self):
        root = self.post_by(self.ana)
        client = self.client_for(self.sam)
        self.assertEqual(client.post(f"{BASE}{root.pk}/repost/").status_code, 201)
        self.assertEqual(client.post(f"{BASE}{root.pk}/repost/").status_code, 200)
        res = client.delete(f"{BASE}{root.pk}/repost/")
        self.assertEqual(res.json()["data"], {"is_reposted": False, "repost_count": 0})

    def test_reply_and_quote_endpoints(self):
        root = self.post_by(self.ana)
        client = self.client_for(self.sam)
        res = client.post(f"{BASE}{root.pk}/replies/", {"content": "hi"}, format="json")
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(res.json()["data"]["kind"], "reply")
        res = client.post(f"{BASE}{root.pk}/quote/", {"content": "so true"}, format="json")
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(res.json()["data"]["quote_of"]["id"], str(root.pk))

    def test_edit_marks_edited(self):
        root = self.post_by(self.ana)
        res = self.client_for(self.ana).patch(f"{BASE}{root.pk}/", {"content": "fixed"}, format="json")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertTrue(res.json()["data"]["is_edited"])
        self.assertEqual(self.client_for(self.sam).patch(
            f"{BASE}{root.pk}/", {"content": "x"}, format="json").status_code, 403)

    def test_share_link_and_chat(self):
        from apps.realtime.dtos import ChatStartDTO
        from apps.realtime.services.chat_service import ChatService

        root = self.post_by(self.ana)
        client = self.client_for(self.sam)
        res = client.post(f"{BASE}{root.pk}/share/", {"channel": "link"}, format="json")
        self.assertEqual(res.json()["data"]["share_count"], 1)

        chat, _, _ = ChatService(actor=self.sam).start_chat(ChatStartDTO(participant_ids=[self.kim.pk], content="hey"))
        with patch("apps.realtime.publisher.EventPublisher.to_chat"):
            res = client.post(f"{BASE}{root.pk}/share/",
                              {"channel": "chat", "chat_ids": [str(chat.pk)], "message": "look"}, format="json")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.json()["data"]["share_count"], 2)
        self.assertEqual(PostShare.objects.filter(post=root, channel="chat").count(), 1)
        from apps.realtime.models import Message
        msg = Message.objects.get(pk=res.json()["data"]["message_ids"][0])
        self.assertEqual((msg.kind, msg.shared_post_id), ("post", root.pk))

    def test_feed_has_no_replies_or_blocked_people(self):
        root = self.post_by(self.ana)
        self.service(self.sam).reply(root, content="reply")
        blocked = self.post_by(self.kim, content="blocked")
        Block.objects.create(blocker=self.sam, blocked=self.kim)
        res = self.client_for(self.sam).get(f"{BASE}feed/")
        ids = [p["id"] for p in res.json()["results"]]
        self.assertIn(str(root.pk), ids)
        self.assertNotIn(str(blocked.pk), ids)
        self.assertTrue(all(p["kind"] != "reply" for p in res.json()["results"]))

    def test_feed_query_count_does_not_grow_with_posts(self):
        client = self.client_for(self.sam)
        for i in range(3):
            self.service(self.kim).repost(self.post_by(self.ana, content=f"p{i}"))
        with CaptureQueriesContext(connection) as small:
            client.get(f"{BASE}feed/")
        for i in range(10):
            self.service(self.kim).quote(self.post_by(self.ana, content=f"q{i}"), content="q")
        with CaptureQueriesContext(connection) as big:
            client.get(f"{BASE}feed/")
        self.assertLessEqual(len(big), len(small) + 2, [q["sql"][:120] for q in big.captured_queries])

    def test_old_comments_endpoint_reads_replies(self):
        root = self.post_by(self.ana)
        client = self.client_for(self.sam)
        self.assertEqual(client.post(f"{BASE}{root.pk}/comments/", {"content": "c"}, format="json").status_code, 201)
        res = client.get(f"{BASE}{root.pk}/comments/")
        self.assertEqual(res.json()["count"], 1)


class FakeRedis:
    def __init__(self):
        self.keys, self.lists = {}, {}

    def set(self, key, value, nx=False, ex=None):
        if nx and key in self.keys:
            return None
        self.keys[key] = value
        return True

    def rpush(self, key, *values):
        self.lists.setdefault(key, []).extend(values)

    def lpop(self, key, count=None):
        items = self.lists.get(key, [])
        out, self.lists[key] = items[:count], items[count:]
        return out or None


class ViewTests(PostTestCase):
    def test_views_count_with_a_cooldown(self):
        root = self.post_by(self.ana)
        recorder = ViewRecorder(FakeRedis())
        now = datetime(2026, 12, 14, 10, tzinfo=dt_timezone.utc)
        item = {"id": str(root.pk), "source": "feed"}
        self.assertEqual(recorder.record(self.sam, [item, item], now=now), 1)  # same frame: once
        self.assertEqual(recorder.record(self.sam, [item], now=now), 0)        # inside the cooldown
        recorder.client.keys.clear()                                           # cooldown passed
        self.assertEqual(recorder.record(self.sam, [item], now=now), 1)
        self.assertEqual(recorder.record(self.ana, [item], now=now), 1)        # the author counts too
        self.assertEqual(recorder.flush(), 3)

        self.assertEqual(stats(root).view_count, 3)
        row = PostViewDaily.objects.get(post=root, viewer=self.sam)
        self.assertEqual((row.views, row.source, row.sources), (2, "feed", {"feed": 2}))
        self.assertTrue(PostViewDaily.objects.get(post=root, viewer=self.ana).is_author)
        self.assertEqual(COOLDOWN, 600)

    def test_visitors_and_bots_are_not_counted(self):
        from django.contrib.auth.models import AnonymousUser
        root = self.post_by(self.ana)
        bot = make_user("bot_00001")
        bot.email = "bot_00001@bots.local"
        bot.save()
        recorder = ViewRecorder(FakeRedis())
        item = [{"id": str(root.pk)}]
        self.assertEqual(recorder.record(AnonymousUser(), item), 0)
        self.assertEqual(recorder.record(bot, item), 0)
        self.assertEqual(recorder.record(self.sam, [{"id": "not-a-uuid"}]), 0)

    def test_analytics_for_the_author_only(self):
        root = self.post_by(self.ana)
        recorder = ViewRecorder(FakeRedis())
        recorder.record(self.sam, [{"id": str(root.pk), "source": "profile"}])
        recorder.flush()
        res = self.client_for(self.ana).get(f"{BASE}{root.pk}/analytics/")
        self.assertEqual(res.status_code, 200, res.content)
        data = res.json()["data"]
        self.assertEqual((data["views"], data["unique_viewers"], data["by_source"]), (1, 1, {"profile": 1}))
        self.assertEqual(self.client_for(self.sam).get(f"{BASE}{root.pk}/analytics/").status_code, 403)


class ThrottleTests(PostTestCase):
    def test_like_toggle_loop_is_capped(self):
        from django.core.cache import cache
        cache.clear()
        root = self.post_by(self.ana)
        client = self.client_for(self.sam)
        codes = [client.post(f"{BASE}{root.pk}/like/").status_code for _ in range(12)]
        self.assertEqual(codes[:10].count(429), 0)
        self.assertEqual(codes[-1], 429)
        # Another post is a separate bucket.
        other = self.post_by(self.ana, content="other")
        self.assertEqual(client.post(f"{BASE}{other.pk}/like/").status_code, 201)
        cache.clear()

    def test_detail_is_the_thread(self):
        root = self.post_by(self.ana)
        reply = self.service(self.sam).reply(root, content="r")
        data = self.client_for(self.kim).get(f"{BASE}{reply.pk}/").json()["data"]
        self.assertEqual([a["id"] for a in data["ancestors"]], [str(root.pk)])
        self.assertEqual(data["post"]["id"], str(reply.pk))
        self.assertEqual(data["replies"]["count"], 0)


class ActivityTests(PostTestCase):
    def test_likers_and_reposters_pages(self):
        root = self.post_by(self.ana)
        LikeService(self.sam).like(root)
        self.service(self.kim).repost(root)
        client = self.client_for(self.ana)
        likes = client.get(f"{BASE}{root.pk}/activity/likes/").json()["data"]
        self.assertEqual([u["username"] for u in likes["results"]], [self.sam.username])
        reposts = client.get(f"{BASE}{root.pk}/activity/reposts/").json()["data"]
        self.assertEqual([u["username"] for u in reposts["results"]], [self.kim.username])


class RecountTests(PostTestCase):
    def test_recount_repairs_drift(self):
        root = self.post_by(self.ana)
        self.service(self.sam).reply(root, content="a")
        PostStats.objects.filter(post=root).update(reply_count=9)
        recount([root.pk])
        self.assertEqual(stats(root).reply_count, 1)
