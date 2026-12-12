"""Accounts tests: profile, discovery, devices list, reauthentication,
providers and the account emails.

    python manage.py test apps.accounts
"""
from allauth.account.models import EmailAddress
from allauth.core import context as allauth_context
from django.contrib.sessions.models import Session
from django.core import mail
from django.core.cache import cache
from django.test import RequestFactory, TestCase, override_settings
from rest_framework.test import APIClient

from apps.accounts.adapters import AccountAdapter
from apps.accounts.models import User, UserPreference, UserSession

BASE = "/api/v1/accounts/"
PASSWORD = "a-Long-pass-123"


def make_user(username: str, **fields) -> User:
    user = User.objects.create_user(username, f"{username}@example.com", PASSWORD, **fields)
    EmailAddress.objects.create(user=user, email=user.email, verified=True, primary=True)
    return user


def signed_in(user: User) -> APIClient:
    """A client signed in through the real login endpoint (so the sign-in
    signal records the session like in production)."""
    client = APIClient(HTTP_USER_AGENT="Mozilla/5.0 (X11; Linux x86_64) Firefox/120.0")
    response = client.post(f"{BASE}login/", {"login": user.username, "password": PASSWORD}, format="json")
    assert response.status_code == 200, response.content
    return client


def messages_of(response) -> list[str]:
    return [e["message"] for e in response.json().get("errors", [])]


class ProfileTests(TestCase):
    def setUp(self):
        self.ana = make_user("ana")
        self.bo = make_user("bo")

    def test_patch_me_saves_and_returns_the_profile(self):
        client = signed_in(self.ana)
        response = client.patch(f"{BASE}me/", {"name": " Ana Rahman ", "bio": "Hi", "location": "Dhaka"},
                                format="json")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["name"], "Ana Rahman")
        self.ana.refresh_from_db()
        self.assertEqual((self.ana.name, self.ana.bio, self.ana.location), ("Ana Rahman", "Hi", "Dhaka"))
        # untouched fields stay
        self.assertIsNone(self.ana.website)

    def test_patch_me_ignores_fields_outside_the_allow_list(self):
        client = signed_in(self.ana)
        client.patch(f"{BASE}me/", {"is_staff": True, "username": "root"}, format="json")
        self.ana.refresh_from_db()
        self.assertFalse(self.ana.is_staff)
        self.assertEqual(self.ana.username, "ana")

    def test_own_profile_has_account_details_others_do_not(self):
        client = signed_in(self.ana)
        own = client.get(f"{BASE}me/").json()
        self.assertEqual(own["emails"][0]["email"], "ana@example.com")
        other = client.get(f"{BASE}users/user/bo/").json()
        for field in ("email", "emails", "preferences", "date_of_birth", "last_login"):
            self.assertNotIn(field, other)
        self.assertIn("follower_count", other)

    def test_private_profile_returns_preview(self):
        self.bo.is_private = True
        self.bo.save()
        data = signed_in(self.ana).get(f"{BASE}users/user/bo/").json()
        self.assertEqual(data["detail"], "This profile is private.")
        self.assertFalse(data["can_view_profile"])
        self.assertNotIn("bio", data)


class SearchTests(TestCase):
    def setUp(self):
        self.ana = make_user("ana")
        self.bob = make_user("bobby", name="Robert")
        self.hidden = make_user("bobhidden")
        UserPreference.objects.create(user=self.hidden, show_in_search=False)
        self.client = signed_in(self.ana)

    def usernames(self, q: str) -> set[str]:
        response = self.client.get(f"{BASE}search/", {"q": q})
        self.assertEqual(response.status_code, 200, response.content)
        return {u["username"] for u in response.json()["results"]}

    def test_finds_by_username_and_name(self):
        self.assertEqual(self.usernames("bob"), {"bobby"})
        self.assertEqual(self.usernames("robert"), {"bobby"})

    def test_never_matches_email(self):
        self.assertEqual(self.usernames("example.com"), set())

    def test_short_query_is_rejected(self):
        self.assertEqual(self.client.get(f"{BASE}search/", {"q": "b"}).status_code, 400)

    def test_list_hides_email_of_others(self):
        results = self.client.get(f"{BASE}all/").json()["results"]
        by_name = {u["username"]: u for u in results}
        self.assertIsNone(by_name["bobby"]["email"])
        self.assertNotIn("bobhidden", by_name)


class SessionTests(TestCase):
    def setUp(self):
        self.ana = make_user("ana")

    def sessions(self, client: APIClient) -> list[dict]:
        response = client.get(f"{BASE}me/sessions/")
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()["data"]

    def test_each_sign_in_is_listed_and_dead_sessions_are_pruned(self):
        laptop, phone = signed_in(self.ana), signed_in(self.ana)
        rows = self.sessions(laptop)
        self.assertEqual(len(rows), 2)
        self.assertEqual(sum(r["is_active"] for r in rows), 1)

        # the phone's session expires / is cleared server-side
        phone_key = phone.cookies["sessionid"].value
        Session.objects.filter(session_key=phone_key).delete()
        self.assertEqual(len(self.sessions(laptop)), 1)
        self.assertFalse(UserSession.objects.filter(session_key=phone_key).exists())

    def test_revoke_other_and_refuse_current(self):
        laptop, phone = signed_in(self.ana), signed_in(self.ana)
        rows = self.sessions(laptop)
        current = next(r for r in rows if r["is_active"])
        other = next(r for r in rows if not r["is_active"])

        response = laptop.delete(f"{BASE}me/sessions/?id={current['id']}")
        self.assertEqual(response.status_code, 403)

        response = laptop.delete(f"{BASE}me/sessions/?id={other['id']}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["data"]), 1)
        self.assertEqual(phone.get(f"{BASE}me/").status_code, 403)  # signed out

    def test_password_change_drops_other_sessions(self):
        laptop, _phone = signed_in(self.ana), signed_in(self.ana)
        response = laptop.post(f"{BASE}change-password/", {
            "current_password": PASSWORD, "new_password1": "An0ther-long-pass", "new_password2": "An0ther-long-pass",
        }, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(UserSession.objects.filter(user=self.ana).count(), 0)
        subjects = [m.subject for m in mail.outbox]
        self.assertTrue(any("Password Changed" in s or "password" in s.lower() for s in subjects), subjects)


class ReauthenticationTests(TestCase):
    def test_wrong_then_right_password(self):
        client = signed_in(make_user("ana"))
        response = client.post(f"{BASE}reauthenticate/", {"password": "nope"}, format="json")
        self.assertEqual(response.status_code, 400)
        response = client.post(f"{BASE}reauthenticate/", {"password": PASSWORD}, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertTrue(response.json()["data"]["authenticated"])

    def test_needs_sign_in(self):
        self.assertEqual(APIClient().post(f"{BASE}reauthenticate/", {"password": "x"}, format="json").status_code, 403)


class ProviderTests(TestCase):
    def test_disconnect_unknown_account(self):
        client = signed_in(make_user("ana"))
        response = client.delete(f"{BASE}provider/manage/?provider=google&account=123")
        self.assertEqual(response.status_code, 400)
        self.assertIn("Account not found.", messages_of(response))

    def test_list_is_empty(self):
        client = signed_in(make_user("ana"))
        self.assertEqual(client.get(f"{BASE}provider/manage/").json()["data"], [])


class AccountEmailTests(TestCase):
    """Every allauth email has an HTML part built on the core layout."""

    def setUp(self):
        self.ana = make_user("ana")

    def render(self, prefix: str, **ctx):
        request = RequestFactory().get("/")
        request.user = self.ana
        with allauth_context.request_context(request):
            adapter = AccountAdapter(request)
            ctx = {"request": request, "email": "ana@example.com", "user": request.user,
                   "timestamp": None, "ip": "1.2.3.4", "user_agent": "Firefox", **ctx}
            message = adapter.render_mail(prefix, "ana@example.com", ctx)
        html = message.alternatives[0][0] if getattr(message, "alternatives", None) else ""
        return message, html

    def test_code_emails(self):
        for prefix in ("account/email/email_confirmation", "account/email/email_confirmation_signup",
                       "account/email/login_code", "account/email/password_reset_code"):
            message, html = self.render(prefix, code="123456")
            self.assertIn("<!doctype html>", html, prefix)
            self.assertIn("123456", html, prefix)
            self.assertIn("Campus &amp; Clubs", html, prefix)

    def test_security_notices(self):
        cases = {
            "account/email/password_changed": {},
            "account/email/password_set": {},
            "account/email/password_reset": {},
            "account/email/email_changed": {"from_email": "a@x.test", "to_email": "b@x.test"},
            "account/email/email_deleted": {"deleted_email": "old@x.test"},
            "account/email/email_added": {"added_email": "new@x.test"},
            "account/email/unknown_account": {"signup_url": "https://x.test/signup"},
            "account/email/account_already_exists": {"password_reset_url": "https://x.test/reset"},
            "account/email/account_deactivated": {},
            "mfa/email/totp_activated": {},
            "mfa/email/totp_deactivated": {},
            "mfa/email/recovery_codes_generated": {},
        }
        for prefix, extra in cases.items():
            message, html = self.render(prefix, **extra)
            self.assertIn("<!doctype html>", html, prefix)
            self.assertTrue(message.subject, prefix)
            for value in extra.values():
                self.assertIn(value, html, prefix)


@override_settings(ACCOUNT_RATE_LIMITS={"login": "2/m/ip", "reauthenticate": "2/m/user", "resend_code": "1/m/ip"})
class RateLimitTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_login_is_limited_per_ip(self):
        make_user("ana")
        client = APIClient()
        codes = [
            client.post(f"{BASE}login/", {"login": "ana", "password": "wrong"}, format="json").status_code
            for _ in range(3)
        ]
        self.assertNotEqual(codes[0], 429)
        self.assertEqual(codes[-1], 429)

    def test_reauthenticate_is_limited_per_user(self):
        client = signed_in(make_user("ana"))
        codes = [
            client.post(f"{BASE}reauthenticate/", {"password": "nope"}, format="json").status_code
            for _ in range(3)
        ]
        self.assertEqual(codes, [400, 400, 429])
        self.assertIn("errors", client.post(f"{BASE}reauthenticate/", {"password": "nope"}, format="json").json())

    def test_resend_code_is_limited(self):
        client = APIClient()
        client.post(f"{BASE}code/resend/", {}, format="json")
        self.assertEqual(client.post(f"{BASE}code/resend/", {}, format="json").status_code, 429)


# ---- two-factor sign-in -------------------------------------------------------

def totp_code(secret: str) -> str:
    from allauth.mfa.totp.internal.auth import format_hotp_value, hotp_value, yield_hotp_counters_from_time
    return format_hotp_value(hotp_value(secret, next(yield_hotp_counters_from_time())))


class TwoFactorTests(TestCase):
    def setUp(self):
        cache.clear()
        self.ana = make_user("ana")
        self.client = signed_in(self.ana)

    def turn_on(self) -> list[str]:
        setup = self.client.get(f"{BASE}me/2fa/authenticator/").json()["data"]
        self.assertTrue(setup["otpauth_url"].startswith("otpauth://totp/"))
        self.assertIn("<svg", setup["qr_svg"])
        response = self.client.post(f"{BASE}me/2fa/authenticator/", {"code": totp_code(setup["secret"])},
                                    format="json")
        self.assertEqual(response.status_code, 200, response.content)
        self.secret = setup["secret"]
        return response.json()["data"]["codes"]

    def test_status_starts_off(self):
        data = self.client.get(f"{BASE}me/2fa/").json()["data"]
        self.assertFalse(data["enabled"])
        self.assertEqual(data["recovery_codes_left"], 0)

    def test_wrong_first_code_is_rejected(self):
        self.client.get(f"{BASE}me/2fa/authenticator/")
        response = self.client.post(f"{BASE}me/2fa/authenticator/", {"code": "000000"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(self.client.get(f"{BASE}me/2fa/").json()["data"]["enabled"])

    def test_turn_on_returns_backup_codes_and_emails(self):
        mail.outbox.clear()
        codes = self.turn_on()
        self.assertEqual(len(codes), 10)
        status = self.client.get(f"{BASE}me/2fa/").json()["data"]
        self.assertTrue(status["enabled"])
        self.assertEqual(status["recovery_codes_left"], 10)
        self.assertTrue(mail.outbox)
        self.assertEqual(self.client.get(f"{BASE}me/2fa/authenticator/").status_code, 409)

    def test_sign_in_asks_for_the_code(self):
        codes = self.turn_on()
        client = APIClient()
        state = client.post(f"{BASE}login/", {"login": "ana", "password": PASSWORD}, format="json").json()["data"]
        self.assertFalse(state["authenticated"])
        self.assertEqual(state["pending_stage"], "mfa_authenticate")
        self.assertEqual(client.post(f"{BASE}2fa/authenticate/", {"code": "000000"}, format="json").status_code, 400)

        state = client.post(f"{BASE}2fa/authenticate/", {"code": codes[0]}, format="json").json()["data"]
        self.assertTrue(state["authenticated"])
        self.assertEqual(client.get(f"{BASE}me/2fa/").json()["data"]["recovery_codes_left"], 9)

    def test_sign_in_with_the_app_code(self):
        self.turn_on()
        cache.clear()  # the activation code was marked as used
        client = APIClient()
        client.post(f"{BASE}login/", {"login": "ana", "password": PASSWORD}, format="json")
        response = client.post(f"{BASE}2fa/authenticate/", {"code": totp_code(self.secret)}, format="json")
        self.assertTrue(response.json()["data"]["authenticated"], response.content)

    def test_no_pending_sign_in(self):
        self.assertEqual(APIClient().post(f"{BASE}2fa/authenticate/", {"code": "123456"}, format="json").status_code,
                         409)

    def test_regenerate_and_turn_off(self):
        old = self.turn_on()
        new = self.client.post(f"{BASE}me/2fa/recovery-codes/").json()["data"]["codes"]
        self.assertEqual(len(new), 10)
        self.assertFalse(set(old) & set(new))
        self.assertEqual(self.client.get(f"{BASE}me/2fa/recovery-codes/").json()["data"]["codes"], new)

        response = self.client.delete(f"{BASE}me/2fa/authenticator/")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertFalse(response.json()["data"]["enabled"])
        self.assertEqual(response.json()["data"]["recovery_codes_left"], 0)

    def test_needs_a_recent_sign_in(self):
        from unittest import mock
        secret = self.client.get(f"{BASE}me/2fa/authenticator/").json()["data"]["secret"]
        with mock.patch("allauth.account.internal.flows.reauthentication.did_recently_authenticate",
                        return_value=False):
            response = self.client.post(f"{BASE}me/2fa/authenticator/", {"code": totp_code(secret)},
                                        format="json")
        self.assertEqual(response.status_code, 403, response.content)
        self.assertEqual(response.json()["errors"][0]["code"], "reauthentication_required")
        self.assertFalse(self.client.get(f"{BASE}me/2fa/").json()["data"]["enabled"])


# ---- privacy and preferences ----------------------------------------------------

class PrivacyTests(TestCase):
    def setUp(self):
        self.ana = make_user("ana")
        self.bo = make_user("bo")
        UserPreference.objects.get_or_create(user=self.ana)
        self.client = signed_in(self.ana)

    def test_defaults(self):
        data = self.client.get(f"{BASE}me/privacy/").json()["data"]
        self.assertEqual(data, {"is_private": False, "show_active_status": True,
                                "message_request_choice": data["message_request_choice"], "read_receipts": True})

    def test_patch_saves_each_setting_where_it_lives(self):
        response = self.client.patch(f"{BASE}me/privacy/", {
            "is_private": True, "show_active_status": False,
            "message_request_choice": "followers", "read_receipts": False,
        }, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        self.ana.refresh_from_db()
        pref = UserPreference.objects.get(user=self.ana)
        self.assertTrue(self.ana.is_private)
        self.assertEqual((pref.show_active_status, pref.message_request_choice, pref.read_receipts),
                         (False, "followers", False))

    def test_bad_choice(self):
        response = self.client.patch(f"{BASE}me/privacy/", {"message_request_choice": "aliens"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_hidden_online_status(self):
        self.client.patch(f"{BASE}me/privacy/", {"show_active_status": False}, format="json")
        self.assertIsNone(signed_in(self.bo).get(f"{BASE}users/user/ana/").json()["status"])
        self.assertIsNotNone(self.client.get(f"{BASE}me/").json()["status"])

    def test_blocked_list_and_unblock(self):
        from apps.connections.models import Block
        Block.objects.create(blocker=self.ana, blocked=self.bo)
        rows = self.client.get(f"{BASE}me/privacy/blocked/").json()["data"]
        self.assertEqual([r["user"]["username"] for r in rows], ["bo"])
        response = self.client.delete(f"{BASE}me/privacy/blocked/{self.bo.pk}/")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["data"], [])
        self.assertEqual(self.client.delete(f"{BASE}me/privacy/blocked/{self.bo.pk}/").status_code, 404)


class PreferenceTests(TestCase):
    def setUp(self):
        self.ana = make_user("ana")
        self.client = signed_in(self.ana)

    def test_get_and_patch(self):
        self.assertTrue(self.client.get(f"{BASE}me/preference/").json()["data"]["show_in_search"])
        response = self.client.patch(f"{BASE}me/preference/", {"show_in_search": False, "read_receipts": False},
                                     format="json")
        self.assertEqual(response.status_code, 200, response.content)
        pref = UserPreference.objects.get(user=self.ana)
        self.assertFalse(pref.show_in_search)
        self.assertTrue(pref.read_receipts)  # privacy lives under me/privacy/


# ---- disable and delete -----------------------------------------------------------

class AccountLifecycleTests(TestCase):
    def setUp(self):
        cache.clear()
        self.ana = make_user("ana")
        self.bo = make_user("bo")
        self.client = signed_in(self.ana)

    def test_deactivate_needs_the_password(self):
        response = self.client.post(f"{BASE}me/deactivate/", {"password": "nope"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.ana.refresh_from_db()
        self.assertIsNone(self.ana.deactivated_at)

    def test_deactivate_hides_and_signs_in_again_to_reactivate(self):
        response = self.client.post(f"{BASE}me/deactivate/", {"password": PASSWORD}, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertFalse(response.json()["data"]["authenticated"])
        self.assertFalse(self.client.get(f"{BASE}session/").json()["data"]["authenticated"])
        self.ana.refresh_from_db()
        self.assertIsNotNone(self.ana.deactivated_at)

        bo = signed_in(self.bo)
        self.assertEqual(bo.get(f"{BASE}users/user/ana/").status_code, 404)
        found = bo.get(f"{BASE}search/", {"q": "ana"}).json()["results"]
        self.assertNotIn("ana", [u["username"] for u in found])

        signed_in(self.ana)
        self.ana.refresh_from_db()
        self.assertIsNone(self.ana.deactivated_at)
        self.assertEqual(bo.get(f"{BASE}users/user/ana/").status_code, 200)

    def test_delete_needs_the_username(self):
        response = self.client.post(f"{BASE}me/delete/", {"password": PASSWORD, "confirm": "bo"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertTrue(User.objects.filter(pk=self.ana.pk).exists())

    def test_delete_is_blocked_while_owning_clubs(self):
        from apps.clubs.models import Club
        Club.objects.create(name="Chess", owner=self.ana)
        response = self.client.post(f"{BASE}me/delete/", {"password": PASSWORD, "confirm": "ana"}, format="json")
        self.assertEqual(response.status_code, 403)
        self.assertTrue(any("Chess" in m for m in messages_of(response)), response.content)

    def test_delete(self):
        response = self.client.post(f"{BASE}me/delete/", {"password": PASSWORD, "confirm": "ANA"}, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertFalse(response.json()["data"]["authenticated"])
        self.assertFalse(User.objects.filter(pk=self.ana.pk).exists())

    def test_delete_removes_personal_content_and_keeps_shared(self):
        from datetime import timedelta
        from django.utils import timezone
        from apps.clubs.models import Club, Event
        from apps.posts.models import Post
        from apps.realtime.models import Chat, Message

        club = Club.objects.create(name="Chess", owner=self.bo)
        own_post = Post.objects.create(author=self.ana, content="mine")
        club_post = Post.objects.create(author=self.ana, club=club, content="for the club")
        start = timezone.now() + timedelta(days=1)
        event = Event.objects.create(club=club, creator=self.ana, title="Meetup", description="x",
                                     start_time=start, end_time=start + timedelta(hours=1))
        chat = Chat.objects.create()
        message = Message.objects.create(chat=chat, sender=self.ana, content="hi bo")

        response = self.client.post(f"{BASE}me/delete/", {"password": PASSWORD, "confirm": "ana"}, format="json")
        self.assertEqual(response.status_code, 200, response.content)

        self.assertFalse(Post.objects.filter(pk=own_post.pk).exists())
        club_post.refresh_from_db()
        event.refresh_from_db()
        message.refresh_from_db()
        self.assertIsNone(club_post.author)
        self.assertIsNone(event.creator)
        self.assertIsNone(message.sender)


class UnavailableAccountTests(TestCase):
    """Disabled and deleted users look the same to others."""

    def setUp(self):
        self.ana = make_user("ana")

    def test_disabled_user_is_a_placeholder(self):
        from django.utils import timezone
        from apps.accounts.serializers.user.profile import UserMinimalSerializer
        self.ana.deactivated_at = timezone.now()
        self.ana.save(update_fields=["deactivated_at"])
        data = UserMinimalSerializer(self.ana).data
        self.assertTrue(data["is_unavailable"])
        self.assertEqual(data["name"], "Unavailable account")
        self.assertIsNone(data["id"])
        self.assertIsNone(data["username"])
        self.assertIsNone(data["avatar"])

    def test_active_user_is_not(self):
        from apps.accounts.serializers.user.profile import UserMinimalSerializer
        data = UserMinimalSerializer(self.ana).data
        self.assertFalse(data["is_unavailable"])
        self.assertEqual(data["username"], "ana")

    def test_deleted_user_is_a_placeholder(self):
        from apps.accounts.serializers.user.profile import UserMinimalSerializer
        from apps.accounts.serializers.user.unavailable import serialize_user
        from apps.realtime.models import Chat, Message
        from apps.realtime.serializers.chat.chat_serializers import MessageSerializer
        self.assertTrue(serialize_user(UserMinimalSerializer, None)["is_unavailable"])
        message = Message.objects.create(chat=Chat.objects.create(), sender=None, content="hi")
        sender = MessageSerializer(message).data["sender"]
        self.assertTrue(sender["is_unavailable"])
        self.assertEqual(sender["name"], "Unavailable account")


class ConfigTests(TestCase):
    def test_lists_google_and_two_factor(self):
        data = APIClient().get(f"{BASE}config/").json()["data"]
        self.assertIn("google", [p["id"] for p in data["socialaccount"]["providers"]])
        self.assertIn("totp", data["mfa"]["supported_types"])
        self.assertTrue(data["account"]["login_by_code_enabled"])


# ---- profile photo --------------------------------------------------------------

def _png(name: str = "me.png"):
    import base64
    from django.core.files.uploadedfile import SimpleUploadedFile
    pixel = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=")
    return SimpleUploadedFile(name, pixel, content_type="image/png")


class AvatarTests(TestCase):
    def setUp(self):
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        storages = override_settings(
            MEDIA_STORAGE_BACKEND="local", MEDIA_PROCESS_ASYNC=False,
            STORAGES={"default": {"BACKEND": "django.core.files.storage.FileSystemStorage",
                                  "OPTIONS": {"location": self.tmp.name,
                                              "base_url": "http://localhost:8000/storage/"}},
                      "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}},
        )
        storages.enable()
        self.addCleanup(storages.disable)
        # A long username makes a long stored path (and URL), as in dev.
        self.ana = make_user("ana_with_a_rather_long_username_for_paths")
        self.client = signed_in(self.ana)

    def test_upload_sets_avatar_and_returns_profile(self):
        response = self.client.post(f"{BASE}me/avatar/", {"file": _png()}, format="multipart")
        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertTrue(body["success"])
        self.assertIn("/storage/", body["data"]["avatar"])
        self.assertEqual(self.client.get(f"{BASE}me/").json()["avatar"], body["data"]["avatar"])

    def test_newest_upload_wins(self):
        first = self.client.post(f"{BASE}me/avatar/", {"file": _png("a.png")}, format="multipart").json()
        second = self.client.post(f"{BASE}me/avatar/", {"file": _png("b.png")}, format="multipart").json()
        self.assertNotEqual(first["data"]["avatar"], second["data"]["avatar"])
        self.assertIn("-b.png", second["data"]["avatar"])

    def test_rejects_non_images(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        clip = SimpleUploadedFile("clip.mp4", b"0000", content_type="video/mp4")
        response = self.client.post(f"{BASE}me/avatar/", {"file": clip}, format="multipart")
        self.assertEqual(response.status_code, 400)
        fake = SimpleUploadedFile("fake.png", b"not really a png", content_type="image/png")
        self.assertEqual(self.client.post(f"{BASE}me/avatar/", {"file": fake}, format="multipart").status_code, 400)
        missing = self.client.post(f"{BASE}me/avatar/", {}, format="multipart")
        self.assertEqual(missing.status_code, 400)

    def test_remove(self):
        self.client.post(f"{BASE}me/avatar/", {"file": _png()}, format="multipart")
        response = self.client.delete(f"{BASE}me/avatar/")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertIsNone(response.json()["data"]["avatar"])

    def test_requires_sign_in(self):
        self.assertIn(APIClient().post(f"{BASE}me/avatar/", {"file": _png()}, format="multipart").status_code,
                      (401, 403))
