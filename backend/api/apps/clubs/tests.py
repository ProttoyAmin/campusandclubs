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


class RoleAssignmentTests(TestCase):
    """Club-wide RoleAssignments mirror Membership.roles, and roles can be
    taken away through DELETE .../assign/ under the same rank rules."""

    def setUp(self):
        from rest_framework.test import APIClient
        from apps.clubs.models import ClubPermission, Membership, Role

        self.client = APIClient()
        self.owner = User.objects.create_user("owner", "owner@example.com", "a-Long-pass-123")
        self.club = Club.objects.create(name="Chess", owner=self.owner)
        self.owner_m = Membership.objects.create(user=self.owner, club=self.club)

        def member(name):
            user = User.objects.create_user(name, f"{name}@example.com", "a-Long-pass-123")
            return Membership.objects.create(user=user, club=self.club)

        self.mod = member("mod")
        self.alice = member("alice")
        self.bob = member("bob")
        self.mod_role = Role.objects.create(club=self.club, name="Mod")
        self.mod_role.permissions.set(ClubPermission.objects.filter(codename__in=["roles.assign", "members.manage"]))
        self.mod.roles.add(self.mod_role)
        self.helper = Role.objects.create(club=self.club, name="Helper")
        self.helper.permissions.set(ClubPermission.objects.filter(codename="posts.create"))

    def assignments(self, membership):
        from apps.clubs.models import RoleAssignment
        return set(RoleAssignment.objects.filter(membership=membership, unit__isnull=True)
                   .values_list("role__name", flat=True))

    def url(self, role):
        return f"/api/v1/clubs/{self.club.pk}/roles/{role.pk}/assign/"

    def test_roles_add_remove_and_clear_are_mirrored(self):
        self.alice.roles.add(self.helper)
        self.assertEqual(self.assignments(self.alice), {"Helper"})
        self.alice.roles.remove(self.helper)
        self.assertEqual(self.assignments(self.alice), set())
        self.alice.roles.add(self.helper, self.mod_role)
        self.alice.roles.clear()
        self.assertEqual(self.assignments(self.alice), set())
        self.helper.memberships.add(self.bob)
        self.assertEqual(self.assignments(self.bob), {"Helper"})

    def test_backfill_creates_only_whats_missing(self):
        from django.core.management import call_command
        from apps.clubs.models import RoleAssignment
        self.alice.roles.add(self.helper)
        RoleAssignment.objects.all().delete()
        call_command("backfill_role_assignments", stdout=open("/dev/null", "w"))
        self.assertEqual(self.assignments(self.alice), {"Helper"})
        self.assertEqual(self.assignments(self.mod), {"Mod"})
        before = RoleAssignment.objects.count()
        call_command("backfill_role_assignments", stdout=open("/dev/null", "w"))
        self.assertEqual(RoleAssignment.objects.count(), before)

    def test_remove_role_through_the_api(self):
        self.alice.roles.add(self.helper)
        self.client.force_authenticate(self.mod.user)
        response = self.client.delete(self.url(self.helper), {"member_ids": [str(self.alice.user_id), str(self.bob.user_id)]}, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["data"], {"removed": [str(self.alice.user_id)], "did_not_have": [str(self.bob.user_id)]})
        self.assertFalse(self.alice.roles.filter(pk=self.helper.pk).exists())
        self.assertEqual(self.assignments(self.alice), set())

    def test_cannot_remove_from_someone_ranked_the_same_or_higher(self):
        self.client.force_authenticate(self.alice.user)
        self.alice.roles.add(self.mod_role)  # alice now ranks the same as mod
        self.client.force_authenticate(self.mod.user)
        response = self.client.delete(self.url(self.helper), {"member_ids": [str(self.alice.user_id)]}, format="json")
        self.assertEqual(response.status_code, 403)
        response = self.client.delete(self.url(self.mod_role), {"member_ids": [str(self.alice.user_id)]}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_plain_member_cannot_remove_roles(self):
        self.bob.roles.add(self.helper)
        self.client.force_authenticate(self.alice.user)
        response = self.client.delete(self.url(self.helper), {"member_ids": [str(self.bob.user_id)]}, format="json")
        self.assertEqual(response.status_code, 403)


class ClubModuleTests(TestCase):
    """Phase 2: modules gate permissions and endpoints, unit roles never count
    club-wide, presets seed modules and roles."""

    def setUp(self):
        from rest_framework.test import APIClient
        from apps.clubs.models import ClubPermission, ClubPreference, Membership, Role

        self.client = APIClient()
        self.owner = User.objects.create_user("mowner", "mowner@example.com", "a-Long-pass-123")
        self.club = Club.objects.create(name="Photo", owner=self.owner)
        self.prefs = ClubPreference.objects.create(club=self.club)
        self.owner_m = Membership.objects.create(user=self.owner, club=self.club)
        user = User.objects.create_user("rev", "rev@example.com", "a-Long-pass-123")
        self.reviewer = Membership.objects.create(user=user, club=self.club)
        reviewer_role = Role.objects.create(club=self.club, name="Reviewer")
        reviewer_role.permissions.set(ClubPermission.objects.filter(codename="applications.review"))
        self.reviewer.roles.add(reviewer_role)
        self.lead_role = Role.objects.create(club=self.club, name="Lead", scope="unit")
        self.lead_role.permissions.set(ClubPermission.objects.filter(codename="unit.lead"))

    def fresh(self, membership):
        from apps.clubs.models import Membership
        return Membership.objects.select_related("club").get(pk=membership.pk)

    def set_modules(self, **flags):
        for field, value in flags.items():
            setattr(self.prefs, field, value)
        self.prefs.save()

    def test_registry_scopes_and_modules(self):
        from apps.clubs.permission_registry import IMPLIED, REGISTRY, Module, Scope, club_level, grouped
        self.assertEqual(REGISTRY["unit.lead"].scopes, frozenset({Scope.UNIT}))
        self.assertIn("units.assign", IMPLIED["roles.manage"])
        self.assertEqual(REGISTRY["applications.review"].module, Module.APPLICATIONS)
        self.assertEqual(club_level({"unit.lead", "posts.create"}), frozenset({"posts.create"}))
        shown = {p["codename"] for g in grouped(modules=set()) for p in g["permissions"]}
        self.assertNotIn("applications.review", shown)
        self.assertNotIn("units.manage", shown)
        self.assertIn("posts.create", shown)
        first = grouped()[0]["permissions"][0]
        self.assertIn("scopes", first)
        self.assertIn("module", first)

    def test_module_off_grants_nothing_even_to_owner(self):
        from apps.clubs.policies.club import ClubPolicy
        self.assertFalse(self.fresh(self.reviewer).has_permission("applications.review"))
        decision = ClubPolicy(self.owner, self.club).require("applications.review")
        self.assertFalse(decision.allowed)
        self.assertIn("Applications is turned off", decision.reason)

        Club.objects.filter(pk=self.club.pk).update(access="application")
        self.assertTrue(self.fresh(self.reviewer).has_permission("applications.review"))

    def test_unit_role_never_counts_club_wide(self):
        self.set_modules(units_enabled=True)
        self.reviewer.roles.add(self.lead_role)
        reviewer = self.fresh(self.reviewer)
        self.assertFalse(reviewer.has_permission("members.manage"))
        self.assertFalse(reviewer.has_permission("unit.lead"))
        from apps.clubs.ranking import Rank
        self.assertLess(reviewer.rank, Rank(95, 0))

    def test_unit_role_cannot_be_assigned_club_wide(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            f"/api/v1/clubs/{self.club.pk}/roles/{self.lead_role.pk}/assign/",
            {"member_ids": [str(self.reviewer.user_id)]}, format="json")
        self.assertEqual(response.status_code, 400, response.content)

    def test_modules_endpoint(self):
        url = f"/api/v1/clubs/{self.club.pk}/settings/modules/"
        self.client.force_authenticate(self.reviewer.user)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, response.content)
        self.assertFalse(response.data["modules"]["applications"])
        self.assertEqual(self.client.patch(url, {"modules": {"units": True}}, format="json").status_code, 403)

        self.client.force_authenticate(self.owner)
        response = self.client.patch(url, {"modules": {"interviews": True}}, format="json")
        self.assertEqual(response.status_code, 400, response.content)

        response = self.client.patch(
            url, {"modules": {"units": True}, "unit_label": "Teams"}, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertTrue(response.data["modules"]["units"])
        self.assertEqual(response.data["unit_label"], "Teams")
        self.assertEqual(response.data["switchable"], ["units"])

    def test_applications_follow_access_not_a_switch(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            f"/api/v1/clubs/{self.club.pk}/settings/modules/",
            {"modules": {"applications": True}}, format="json")
        self.assertEqual(response.status_code, 400, response.content)

        url = f"/api/v1/clubs/{self.club.pk}/settings/joining/"
        response = self.client.patch(
            url, {"access": "application", "requires_interview": True}, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        modules = self.client.get(f"/api/v1/clubs/{self.club.pk}/settings/modules/").data["modules"]
        self.assertTrue(modules["applications"] and modules["interviews"])

    def test_waiting_applications_stay_reviewable_after_switching_away(self):
        from apps.clubs.models import MembershipApplication
        applicant = User.objects.create_user("appl", "appl@example.com", "a-Long-pass-123")
        Club.objects.filter(pk=self.club.pk).update(access="application")
        MembershipApplication.objects.create(club=self.club, applicant=applicant)

        self.client.force_authenticate(self.owner)
        url = f"/api/v1/clubs/{self.club.pk}/settings/joining/"
        response = self.client.patch(url, {"access": "instant"}, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.data["waiting_applications"], 1)
        self.assertTrue(self.fresh(self.reviewer).has_permission("applications.review"))

        MembershipApplication.objects.filter(club=self.club).update(status="rejected")
        self.assertFalse(self.fresh(self.reviewer).has_permission("applications.review"))

    def test_joining_endpoint_checks_rules_together(self):
        url = f"/api/v1/clubs/{self.club.pk}/settings/joining/"
        self.client.force_authenticate(self.reviewer.user)
        self.assertEqual(self.client.get(url).status_code, 403)

        self.client.force_authenticate(self.owner)
        data = self.client.get(url).data
        self.assertEqual(data["access"], "instant")
        self.assertFalse(data["can_limit_scope"])

        # A secret club can only be joined by invite
        response = self.client.patch(url, {"privacy": "secret", "access": "instant"}, format="json")
        self.assertEqual(response.status_code, 400, response.content)
        self.assertEqual(response.data["errors"][0]["param"], "access")
        # A club without an institute stays open
        response = self.client.patch(url, {"scope": "exclusive"}, format="json")
        self.assertEqual(response.status_code, 400, response.content)

        response = self.client.patch(url, {
            "privacy": "private", "access": "invite_only", "leave_application": True}, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        self.club.refresh_from_db()
        self.prefs.refresh_from_db()
        self.assertEqual((self.club.privacy, self.club.access), ("private", "invite_only"))
        self.assertTrue(self.prefs.leave_application)

    def test_catalogue_hides_modules_that_are_off(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(f"/api/v1/clubs/{self.club.pk}/permissions/")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertNotIn("applications.review", response.data["permissions"])
        self.assertNotIn("units.manage", response.data["permissions"])
        shown = {p["codename"] for g in response.data["groups"] for p in g["permissions"]}
        self.assertNotIn("forms.manage", shown)

    def test_university_preset_seeds_modules_roles_and_units(self):
        from apps.clubs.models import ClubUnit, ClubPreference, DepartmentTemplate, Role
        hr = DepartmentTemplate.objects.create(name="HR")
        pr = DepartmentTemplate.objects.create(name="PR")
        self.client.force_authenticate(self.owner)
        response = self.client.post("/api/v1/clubs/", {
            "name": "Robotics Society", "privacy": "public", "scope": "open",
            "access": "application", "preset": "university",
            "department_templates": [hr.pk, pr.pk],
        }, format="multipart")
        self.assertEqual(response.status_code, 201, response.content)
        club = Club.objects.get(pk=response.data["id"])
        prefs = ClubPreference.objects.get(club=club)
        from apps.clubs.modules import enabled_modules
        self.assertTrue({"applications", "interviews", "units"} <= enabled_modules(club))
        self.assertTrue(prefs.requires_interview and prefs.leave_application)
        self.assertEqual(prefs.unit_label, "Departments")
        self.assertEqual(set(ClubUnit.objects.filter(club=club).values_list("name", flat=True)), {"HR", "PR"})
        scopes = dict(Role.objects.filter(club=club).values_list("name", "scope"))
        self.assertEqual(scopes["Lead"], "unit")
        self.assertEqual(scopes["Executive"], "unit")
        self.assertEqual(scopes["Moderator"], "club")

    def test_simple_preset_keeps_modules_off(self):
        from apps.clubs.models import ClubPreference
        self.client.force_authenticate(self.owner)
        response = self.client.post("/api/v1/clubs/", {
            "name": "Board Games", "privacy": "public", "scope": "open", "access": "instant",
        }, format="json")
        self.assertEqual(response.status_code, 201, response.content)
        prefs = ClubPreference.objects.get(club_id=response.data["id"])
        from apps.clubs.modules import enabled_modules
        self.assertFalse(prefs.units_enabled or prefs.requires_interview)
        self.assertEqual(enabled_modules(Club.objects.get(pk=response.data["id"])), frozenset())


class UnitTests(TestCase):
    """Phase 3: unit tree, members, leads, unit roles and reach."""

    PASS = "a-Long-pass-123"

    def setUp(self):
        from rest_framework.test import APIClient
        from apps.clubs.models import ClubPermission, ClubPreference, Membership, Role

        self.client = APIClient()
        self.owner = User.objects.create_user("uowner", "uowner@example.com", self.PASS)
        self.club = Club.objects.create(name="Units Club", owner=self.owner)
        self.prefs = ClubPreference.objects.create(club=self.club, units_enabled=True)
        self.owner_m = Membership.objects.create(user=self.owner, club=self.club)

        def member(name):
            u = User.objects.create_user(name, f"{name}@example.com", self.PASS)
            return Membership.objects.create(user=u, club=self.club)

        self.alice = member("alice")   # will lead HR
        self.bob = member("bob")       # plain HR member
        self.carol = member("carol")   # not in HR
        self.exec_role = Role.objects.create(club=self.club, name="Executive", scope="unit")
        self.exec_role.permissions.set(ClubPermission.objects.filter(codename__in=["posts.create"]))
        self.base = f"/api/v1/clubs/{self.club.pk}"

    def as_user(self, m):
        self.client.force_authenticate(m.user)

    def url(self, tail=""):
        return f"{self.base}/units/{tail}"

    def make_unit(self, name, parent=None):
        self.as_user(self.owner_m)
        r = self.client.post(self.url(), {"name": name, "parent": parent}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()["data"]["id"]

    def fresh(self, m):
        from apps.clubs.models import Membership
        return Membership.objects.select_related("club", "user").get(pk=m.pk)

    def test_units_off_is_404(self):
        self.prefs.units_enabled = False
        self.prefs.save()
        self.as_user(self.owner_m)
        self.assertEqual(self.client.get(self.url()).status_code, 404)

    def test_create_tree_depth_and_cycles(self):
        hr = self.make_unit("HR")
        sub = self.make_unit("Recruiting", parent=hr)
        leaf = self.make_unit("Campus", parent=sub)
        r = self.client.post(self.url(), {"name": "Too deep", "parent": leaf}, format="json")
        self.assertEqual(r.status_code, 400)
        r = self.client.patch(self.url(f"{hr}/"), {"parent": leaf}, format="json")
        self.assertEqual(r.status_code, 400)
        r = self.client.post(self.url(), {"name": "hr"}, format="json")
        self.assertEqual(r.status_code, 400)  # name taken, case-insensitive
        units = self.client.get(self.url()).json()["data"]["units"]
        self.assertEqual([(u["name"], u["depth"]) for u in units],
                         [("HR", 1), ("Recruiting", 2), ("Campus", 3)])

    def test_plain_member_cannot_create(self):
        self.as_user(self.bob)
        r = self.client.post(self.url(), {"name": "X"}, format="json")
        self.assertEqual(r.status_code, 403)

    def test_members_lead_and_reach(self):
        from apps.clubs import units as unit_rules
        from apps.clubs.models import ClubUnit
        hr = self.make_unit("HR")
        sub = self.make_unit("Recruiting", parent=hr)
        ids = [str(self.alice.user_id), str(self.bob.user_id)]
        r = self.client.post(self.url(f"{hr}/members/"), {"user_ids": ids}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(len(r.json()["data"]["added"]), 2)

        # lead must be in the unit
        r = self.client.put(self.url(f"{hr}/lead/"), {"user_id": str(self.carol.user_id)}, format="json")
        self.assertEqual(r.status_code, 400)
        r = self.client.put(self.url(f"{hr}/lead/"), {"user_id": str(self.alice.user_id)}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["data"]["lead"]["username"], "alice")

        alice = self.fresh(self.alice)
        hr_unit = ClubUnit.objects.get(pk=hr)
        sub_unit = ClubUnit.objects.get(pk=sub)
        # unit.lead reaches HR and the units under it, never club-wide
        self.assertTrue(unit_rules.has_permission_in(alice, hr_unit, "members.manage"))
        self.assertTrue(unit_rules.has_permission_in(alice, sub_unit, "posts.manage"))
        self.assertFalse(alice.has_permission("members.manage"))

        # the lead can add people to their unit and give unit roles there
        self.as_user(alice)
        r = self.client.post(self.url(f"{sub}/members/"), {"user_ids": [str(self.bob.user_id)]}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        r = self.client.post(f"{self.base}/roles/{self.exec_role.pk}/assign/",
                             {"member_ids": [str(self.bob.user_id)], "unit_id": hr}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        # but not club-wide roles, and not outside their unit
        r = self.client.post(f"{self.base}/roles/{self.exec_role.pk}/assign/",
                             {"member_ids": [str(self.bob.user_id)]}, format="json")
        self.assertIn(r.status_code, (400, 403))
        other = self.make_unit("Media")
        self.as_user(alice)
        r = self.client.post(self.url(f"{other}/members/"), {"user_ids": [str(self.carol.user_id)]}, format="json")
        self.assertEqual(r.status_code, 403)

        # bob's unit role shows in the unit members list and in club detail
        self.as_user(self.bob)
        rows = self.client.get(self.url(f"{hr}/members/")).json()["data"]
        bob_row = next(row for row in rows if row["membership"]["username"] == "bob")
        self.assertEqual([x["name"] for x in bob_row["roles"]], ["Executive"])
        detail = self.client.get(f"{self.base}/").json()
        detail = detail.get("data", detail)
        self.assertIn("posts.create", detail["me_unit_permissions"].get(str(hr), []))
        self.assertNotIn("posts.create", detail["me_permissions"])

    def test_remove_member_needs_rank_and_drops_unit_roles(self):
        from apps.clubs.models import RoleAssignment
        hr = self.make_unit("HR")
        ids = [str(self.alice.user_id), str(self.bob.user_id)]
        self.client.post(self.url(f"{hr}/members/"), {"user_ids": ids}, format="json")
        self.client.put(self.url(f"{hr}/lead/"), {"user_id": str(self.alice.user_id)}, format="json")
        self.client.post(f"{self.base}/roles/{self.exec_role.pk}/assign/",
                         {"member_ids": [str(self.bob.user_id)], "unit_id": hr}, format="json")
        # bob can't remove the lead
        self.as_user(self.bob)
        r = self.client.delete(self.url(f"{hr}/members/{self.alice.user_id}/"))
        self.assertEqual(r.status_code, 403)
        # the lead removes bob; his Executive role in HR goes too
        self.as_user(self.fresh(self.alice))
        r = self.client.delete(self.url(f"{hr}/members/{self.bob.user_id}/"))
        self.assertEqual(r.status_code, 204, r.content)
        self.assertFalse(RoleAssignment.objects.filter(membership=self.bob, unit_id=hr).exists())

    def test_archive_hides_subtree_and_grants_nothing(self):
        from apps.clubs import units as unit_rules
        from apps.clubs.models import ClubUnit
        hr = self.make_unit("HR")
        sub = self.make_unit("Recruiting", parent=hr)
        self.client.post(self.url(f"{hr}/members/"), {"user_ids": [str(self.alice.user_id)]}, format="json")
        self.client.put(self.url(f"{hr}/lead/"), {"user_id": str(self.alice.user_id)}, format="json")
        r = self.client.delete(self.url(f"{hr}/"))
        self.assertEqual(r.json()["data"]["archived"], 2)
        self.assertEqual(self.client.get(self.url()).json()["data"]["units"], [])
        unit = ClubUnit.objects.get(pk=sub)
        self.assertFalse(unit_rules.has_permission_in(self.fresh(self.alice), unit, "members.manage"))

    def test_role_scope_on_create(self):
        self.as_user(self.owner_m)
        r = self.client.post(f"{self.base}/roles/", {"name": "Coordinator", "scope": "unit",
                                                     "permissions": []}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["role"]["scope"], "unit")
        self.prefs.units_enabled = False
        self.prefs.save()
        r = self.client.post(f"{self.base}/roles/", {"name": "Other", "scope": "unit",
                                                     "permissions": []}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_leaving_drops_unit_roles(self):
        from apps.clubs.models import RoleAssignment
        from apps.clubs.repositories import MembershipRepository
        hr = self.make_unit("HR")
        self.client.post(self.url(f"{hr}/members/"), {"user_ids": [str(self.alice.user_id)]}, format="json")
        self.client.put(self.url(f"{hr}/lead/"), {"user_id": str(self.alice.user_id)}, format="json")
        MembershipRepository().leave(self.fresh(self.alice))
        self.assertFalse(RoleAssignment.objects.filter(membership=self.alice).exists())

    def test_backfill_unit_leads(self):
        from django.core.management import call_command
        from apps.clubs.models import ClubUnit, UnitMembership, RoleAssignment
        unit = ClubUnit.objects.create(club=self.club, name="Old", head=self.carol)
        call_command("backfill_unit_leads", stdout=__import__("io").StringIO())
        self.assertTrue(UnitMembership.objects.filter(membership=self.carol, unit=unit).exists())
        self.assertTrue(RoleAssignment.objects.filter(
            membership=self.carol, unit=unit, role__permissions__codename="unit.lead").exists())

    def test_lead_role_only_through_lead_picker(self):
        from apps.clubs import units as unit_rules
        hr = self.make_unit("HR")
        self.client.post(self.url(f"{hr}/members/"), {"user_ids": [str(self.bob.user_id)]}, format="json")
        lead = unit_rules.lead_role_for(self.club)
        r = self.client.post(f"{self.base}/roles/{lead.pk}/assign/",
                             {"member_ids": [str(self.bob.user_id)], "unit_id": hr}, format="json")
        self.assertEqual(r.status_code, 400)
        roles = self.client.get(f"{self.base}/roles/").json()["roles"]
        self.assertTrue(next(x for x in roles if x["id"] == lead.pk)["is_unit_lead"])

    def test_post_in_a_unit(self):
        from rest_framework.exceptions import PermissionDenied, ValidationError
        from apps.posts.services.post_service import PostService
        from apps.posts.policies.post import PostPolicy
        hr = self.make_unit("HR")
        media = self.make_unit("Media")
        ids = [str(self.alice.user_id), str(self.bob.user_id)]
        self.client.post(self.url(f"{hr}/members/"), {"user_ids": ids}, format="json")
        self.client.put(self.url(f"{hr}/lead/"), {"user_id": str(self.alice.user_id)}, format="json")
        self.client.post(f"{self.base}/roles/{self.exec_role.pk}/assign/",
                         {"member_ids": [str(self.bob.user_id)], "unit_id": hr}, format="json")
        # @everyone may hold posts.create already; take it away to test the unit grant
        from apps.clubs.models import Role
        for r in Role.objects.filter(club=self.club, is_everyone=True):
            r.permissions.remove(*r.permissions.filter(codename="posts.create"))
        bob = PostService(actor=self.bob.user)
        with self.assertRaises(PermissionDenied):
            bob.create_posts(content="x", clubs=[self.club])
        with self.assertRaises(PermissionDenied):
            bob.create_posts(content="x", clubs=[self.club], unit=media)
        with self.assertRaises(ValidationError):
            bob.create_posts(content="x", clubs=[], unit=hr)
        post = bob.create_posts(content="HR news", clubs=[self.club], unit=hr)[0]
        self.assertEqual(post.unit_id, hr)
        r = self.client.get(f"{self.base}/posts/?unit={hr}")
        self.assertEqual([p["unit"]["id"] for p in r.json()["results"]], [hr])
        self.assertEqual(self.client.get(f"{self.base}/posts/?unit={media}").json()["results"], [])
        # the HR lead may remove it (they outrank bob in HR); carol may not
        post.refresh_from_db()
        self.assertTrue(PostPolicy(self.alice.user, post).can_moderate().allowed)
        self.assertFalse(PostPolicy(self.carol.user, post).can_moderate().allowed)


class ApplicationReviewTests(TestCase):
    """Approve, interview and reject, one at a time or many at once, with an
    optional unit pick on approval."""

    def setUp(self):
        from rest_framework.test import APIClient
        from apps.clubs.models import ClubPreference, ClubUnit, Membership, MembershipApplication

        self.client = APIClient()
        self.owner = User.objects.create_user("aowner", "aowner@example.com", "a-Long-pass-123")
        self.club = Club.objects.create(name="Chess", owner=self.owner, access="application")
        self.prefs = ClubPreference.objects.create(club=self.club, units_enabled=True)
        Membership.objects.create(user=self.owner, club=self.club)
        self.unit = ClubUnit.objects.create(club=self.club, name="Events")
        self.apps = []
        for i in range(3):
            user = User.objects.create_user(f"ap{i}", f"ap{i}@example.com", "a-Long-pass-123")
            self.apps.append(MembershipApplication.objects.create(club=self.club, applicant=user))
        self.client.force_authenticate(self.owner)
        self.url = f"/api/v1/clubs/{self.club.pk}/applications/review/"

    def ids(self, *apps):
        return [a.pk for a in apps]

    def test_interview_first_when_required(self):
        self.prefs.requires_interview = True
        self.prefs.save()
        response = self.client.post(self.url, {"action": "approve", "application_ids": self.ids(*self.apps)}, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.data["done"], [])
        self.assertEqual(len(response.data["skipped"]), 3)

        response = self.client.post(self.url, {"action": "interview", "application_ids": self.ids(*self.apps[:2])}, format="json")
        self.assertEqual(sorted(response.data["done"]), sorted(self.ids(*self.apps[:2])))

        response = self.client.post(self.url, {
            "action": "approve", "application_ids": self.ids(*self.apps), "unit_ids": [self.unit.pk]}, format="json")
        self.assertEqual(sorted(response.data["done"]), sorted(self.ids(*self.apps[:2])))
        self.assertEqual([s["id"] for s in response.data["skipped"]], [self.apps[2].pk])
        from apps.clubs.models import UnitMembership
        self.assertEqual(UnitMembership.objects.filter(unit=self.unit).count(), 2)

    def test_approve_without_units_and_reject(self):
        url = f"/api/v1/clubs/{self.club.pk}/applications/{self.apps[0].pk}/approve/"
        response = self.client.post(url, {}, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        from apps.clubs.models import Membership, UnitMembership
        self.assertTrue(Membership.objects.filter(club=self.club, user=self.apps[0].applicant).exists())
        self.assertFalse(UnitMembership.objects.exists())

        response = self.client.post(self.url, {"action": "reject", "application_ids": self.ids(*self.apps)}, format="json")
        self.assertEqual(sorted(response.data["done"]), sorted(self.ids(*self.apps[1:])))

    def test_interview_needs_interviews_on(self):
        url = f"/api/v1/clubs/{self.club.pk}/applications/{self.apps[0].pk}/interview/"
        self.assertEqual(self.client.post(url).status_code, 400)

    def test_unit_pick_needs_units_on(self):
        self.prefs.units_enabled = False
        self.prefs.save()
        response = self.client.post(self.url, {
            "action": "approve", "application_ids": self.ids(self.apps[0]), "unit_ids": [self.unit.pk]}, format="json")
        self.assertEqual(response.status_code, 400, response.content)

    def test_joining_another_way_settles_open_application(self):
        from apps.clubs.models.enums import JoinMethod
        from apps.clubs.services.club.club_service import ClubService
        ClubService(actor=self.owner).admit(self.club, self.apps[0].applicant, join_method=JoinMethod.INVITE)
        self.apps[0].refresh_from_db()
        self.assertEqual(self.apps[0].status, "approved")
