"""Club tests.

    python manage.py test apps.clubs
"""
from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.accounts.models import User
from apps.clubs.models import Club


class ClubSlugTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", "owner@example.com", "a-Long-pass-123")

    def club(self, name: str) -> Club:
        return Club.objects.create(name=name, owner=self.owner)

    def test_slug_is_built_from_the_name(self):
        self.assertEqual(self.club("Chess Society").slug, "local-chess-society")

    def test_same_name_gets_a_numbered_slug(self):
        slugs = [self.club("Chess").slug for _ in range(3)]
        self.assertEqual(slugs, ["local-chess", "local-chess-2", "local-chess-3"])

    def test_rename_rebuilds_the_slug_and_frees_the_old_one(self):
        chess = self.club("Chess")
        chess.name, chess.slug = "Go", ""
        chess.save()
        self.assertEqual(chess.slug, "local-go")
        self.assertEqual(self.club("Chess").slug, "local-chess")

    def test_saving_again_keeps_the_slug(self):
        chess = self.club("Chess")
        chess.about = "Weekly games"
        chess.save()
        chess.refresh_from_db()
        self.assertEqual(chess.slug, "local-chess")

    def test_database_rejects_a_duplicate_slug(self):
        self.club("Chess")
        other = self.club("Draughts")
        other.slug = "local-chess"
        with self.assertRaises(IntegrityError), transaction.atomic():
            other.save()

    def test_symbols_only_name_falls_back(self):
        self.assertEqual(self.club("!!!").slug, "local-club")


class InviteRankTests(TestCase):
    """Pausing or removing an invite needs invites.manage and a creator who
    ranks below you (or your own invite). Nobody but the owner touches the
    owner's invites."""

    def setUp(self):
        from django.utils import timezone
        from rest_framework.test import APIClient
        from apps.clubs.models import ClubPermission, Invite, Membership, Role
        from apps.clubs.models.enums import InviteType

        self.client = APIClient()
        self.owner = User.objects.create_user("owner", "owner@example.com", "a-Long-pass-123")
        self.club = Club.objects.create(name="Chess", owner=self.owner)
        Membership.objects.create(user=self.owner, club=self.club)

        def member(name, *codenames):
            user = User.objects.create_user(name, f"{name}@example.com", "a-Long-pass-123")
            membership = Membership.objects.create(user=user, club=self.club)
            if codenames:
                role = Role.objects.create(club=self.club, name="R " + name)
                role.permissions.set(ClubPermission.objects.filter(codename__in=codenames))
                membership.roles.add(role)
            return user

        self.senior = member("senior", "invites.manage", "members.manage")
        self.junior = member("junior", "invites.manage")
        self.peer = member("peer", "invites.manage")
        gone = member("gone", "invites.manage")
        Membership.objects.filter(user=gone).update(left_at=timezone.now())

        def invite(user, code):
            return Invite.objects.create(club=self.club, created_by=user, code=code,
                                         invite_type=InviteType.CLUB)

        self.invites = {u.username: invite(u, f"code-{u.username}")
                        for u in (self.owner, self.senior, self.junior, gone)}

    def remove(self, actor, creator):
        self.client.force_authenticate(actor)
        code = self.invites[creator].code
        return self.client.delete(f"/api/v1/clubs/{self.club.pk}/invites/{code}/remove/").status_code

    def test_lower_ranked_member_cannot_remove_a_higher_ranked_invite(self):
        self.assertEqual(self.remove(self.junior, "senior"), 403)
        self.assertEqual(self.remove(self.junior, "owner"), 403)

    def test_equal_rank_cannot_either(self):
        self.assertEqual(self.remove(self.peer, "junior"), 403)

    def test_higher_rank_own_invite_and_former_members(self):
        self.assertEqual(self.remove(self.senior, "junior"), 204)
        self.assertEqual(self.remove(self.junior, "gone"), 204)
        self.assertEqual(self.remove(self.senior, "senior"), 204)

    def test_admins_other_than_the_owner_cannot_touch_the_owners_invites(self):
        self.assertEqual(self.remove(self.senior, "owner"), 403)

    def test_owner_removes_any(self):
        self.assertEqual(self.remove(self.owner, "senior"), 204)

    def test_pause_follows_the_same_rule(self):
        self.client.force_authenticate(self.junior)
        url = f"/api/v1/clubs/{self.club.pk}/invites/{self.invites['senior'].code}/pause/"
        self.assertEqual(self.client.patch(url, {"status": "paused"}, format="json").status_code, 403)

    def test_list_says_which_invites_the_viewer_can_manage(self):
        self.client.force_authenticate(self.junior)
        rows = self.client.get(f"/api/v1/clubs/{self.club.pk}/invites/").json()["results"]
        flags = {r["code"]: r["can_manage"] for r in rows}
        self.assertEqual(flags, {"code-owner": False, "code-senior": False,
                                 "code-junior": True, "code-gone": True})
