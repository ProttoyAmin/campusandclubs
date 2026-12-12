"""connections/: follows, requests and blocks through the HTTP API."""
from unittest import mock

from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User

from .models import Block, Follow, FollowStatus

BASE = "/api/v1/connections/"


def make_user(username: str, **fields) -> User:
    return User.objects.create_user(username, f"{username}@example.com", "a-Long-pass-123", **fields)


def client_for(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


class _Base(TestCase):
    def setUp(self):
        cache.clear()
        self.ana = make_user("ana")
        self.bo = make_user("bo")
        self.cy = make_user("cy", is_private=True)
        self.client = client_for(self.ana)
        patcher = mock.patch("apps.connections.services.notices._notifier")
        self.notifier = patcher.start().return_value
        self.addCleanup(patcher.stop)

    def rel(self, response):
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()["data"]


class FollowTests(_Base):
    def test_follow_public_then_unfollow(self):
        data = self.rel(self.client.post(f"{BASE}users/{self.bo.pk}/follow/"))
        self.assertEqual(data["following"], "following")
        self.assertTrue(Follow.objects.filter(follower=self.ana, following=self.bo, status="accepted").exists())
        self.notifier.notify.assert_called_once()

        data = self.rel(self.client.delete(f"{BASE}users/{self.bo.pk}/follow/"))
        self.assertEqual(data["following"], "none")
        self.notifier.withdraw.assert_called_once()

    def test_follow_twice_changes_nothing(self):
        self.client.post(f"{BASE}users/{self.bo.pk}/follow/")
        self.rel(self.client.post(f"{BASE}users/{self.bo.pk}/follow/"))
        self.assertEqual(Follow.objects.filter(follower=self.ana, following=self.bo).count(), 1)

    def test_cannot_follow_yourself(self):
        self.assertEqual(self.client.post(f"{BASE}users/{self.ana.pk}/follow/").status_code, 403)

    def test_private_account_gets_a_request(self):
        data = self.rel(self.client.post(f"{BASE}users/{self.cy.pk}/follow/"))
        self.assertEqual(data["following"], "requested")

        cy = client_for(self.cy)
        requests = cy.get(f"{BASE}requests/").json()["results"]
        self.assertEqual([r["user"]["username"] for r in requests], ["ana"])
        sent = self.client.get(f"{BASE}requests/sent/").json()["results"]
        self.assertEqual([r["user"]["username"] for r in sent], ["cy"])

        data = self.rel(cy.post(f"{BASE}requests/{self.ana.pk}/accept/"))
        self.assertEqual(data["followed_by"], "following")
        self.assertEqual(Follow.objects.get(follower=self.ana, following=self.cy).status, FollowStatus.ACCEPTED)

    def test_reject_and_cancel(self):
        self.client.post(f"{BASE}users/{self.cy.pk}/follow/")
        cy = client_for(self.cy)
        data = self.rel(cy.post(f"{BASE}requests/{self.ana.pk}/reject/"))
        self.assertEqual(data["followed_by"], "none")
        self.assertEqual(cy.post(f"{BASE}requests/{self.ana.pk}/reject/").status_code, 404)

        self.client.post(f"{BASE}users/{self.cy.pk}/follow/")
        data = self.rel(self.client.delete(f"{BASE}users/{self.cy.pk}/follow/"))
        self.assertEqual(data["following"], "none")
        self.assertFalse(Follow.objects.filter(follower=self.ana, following=self.cy).exists())

    def test_accept_all(self):
        bo = client_for(self.bo)
        self.client.post(f"{BASE}users/{self.cy.pk}/follow/")
        bo.post(f"{BASE}users/{self.cy.pk}/follow/")
        response = client_for(self.cy).post(f"{BASE}requests/accept-all/")
        self.assertEqual(response.json()["data"]["accepted"], 2)
        self.assertEqual(Follow.objects.filter(following=self.cy, status="accepted").count(), 2)

    def test_remove_follower(self):
        client_for(self.bo).post(f"{BASE}users/{self.ana.pk}/follow/")
        data = self.rel(self.client.delete(f"{BASE}users/{self.bo.pk}/follower/"))
        self.assertEqual(data["followed_by"], "none")
        self.assertEqual(self.client.delete(f"{BASE}users/{self.bo.pk}/follower/").status_code, 404)

    def test_lists_follow_profile_visibility(self):
        Follow.objects.create(follower=self.bo, following=self.cy, status="accepted")
        # cy is private and ana doesn't follow her
        self.assertEqual(self.client.get(f"{BASE}users/{self.cy.pk}/followers/").status_code, 403)
        Follow.objects.create(follower=self.ana, following=self.cy, status="accepted")
        names = [u["username"] for u in self.client.get(f"{BASE}users/{self.cy.pk}/followers/").json()["results"]]
        self.assertEqual(names, ["ana", "bo"])  # newest first
        names = [u["username"] for u in self.client.get(f"{BASE}users/{self.bo.pk}/following/").json()["results"]]
        self.assertEqual(names, ["cy"])

    def test_disabled_users_are_hidden_from_lists_and_cant_be_followed(self):
        from django.utils import timezone
        Follow.objects.create(follower=self.bo, following=self.ana, status="accepted")
        self.bo.deactivated_at = timezone.now()
        self.bo.save(update_fields=["deactivated_at"])
        self.assertEqual(self.client.get(f"{BASE}users/{self.ana.pk}/followers/").json()["count"], 0)
        self.assertEqual(self.client.post(f"{BASE}users/{self.bo.pk}/follow/").status_code, 403)

    def test_suggestions_skip_people_you_follow(self):
        Follow.objects.create(follower=self.ana, following=self.bo, status="accepted")
        names = [u["username"] for u in self.client.get(f"{BASE}suggestions/").json()["results"]]
        self.assertNotIn("bo", names)
        self.assertNotIn("ana", names)


class BlockTests(_Base):
    def test_block_removes_follows_and_stops_following(self):
        Follow.objects.create(follower=self.ana, following=self.bo, status="accepted")
        Follow.objects.create(follower=self.bo, following=self.ana, status="accepted")
        data = self.rel(self.client.post(f"{BASE}users/{self.bo.pk}/block/"))
        self.assertTrue(data["is_blocked"])
        self.assertFalse(data["can_follow"])
        self.assertFalse(Follow.objects.filter(follower__in=[self.ana, self.bo]).exists())
        self.assertEqual(client_for(self.bo).post(f"{BASE}users/{self.ana.pk}/follow/").status_code, 403)
        self.assertEqual(self.notifier.withdraw.call_count, 2)

        data = self.rel(self.client.delete(f"{BASE}users/{self.bo.pk}/block/"))
        self.assertFalse(data["is_blocked"])
        self.assertFalse(Block.objects.exists())
        self.assertEqual(self.client.delete(f"{BASE}users/{self.bo.pk}/block/").status_code, 404)

    def test_cannot_block_yourself(self):
        self.assertEqual(self.client.post(f"{BASE}users/{self.ana.pk}/block/").status_code, 403)


class RelationshipTests(_Base):
    def test_mutual(self):
        Follow.objects.create(follower=self.ana, following=self.bo, status="accepted")
        Follow.objects.create(follower=self.bo, following=self.ana, status="accepted")
        data = self.rel(self.client.get(f"{BASE}users/{self.bo.pk}/relationship/"))
        self.assertTrue(data["is_mutual"])

    def test_needs_sign_in(self):
        self.assertIn(APIClient().get(f"{BASE}users/{self.bo.pk}/relationship/").status_code, (401, 403))
