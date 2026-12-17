"""Email tests: templates, the send pipeline, the club broadcast endpoint
and the Resend webhooks.

    python manage.py test apps.communications
"""
import json
from typing import ClassVar
from unittest import mock

from anymail.signals import AnymailTrackingEvent, EventType, tracking
from django.core import mail
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.clubs.models import Club, Membership
from apps.communications.delivery import DeliveryResult, DeliveryStatus, get_email_strategy
from apps.communications.delivery.backend import DjangoBackendStrategy
from apps.communications.emails import (
    AffiliationConfirmationEmail,
    ClubAnnouncementEmail,
    MembershipApprovalEmail,
)
from apps.accounts.emails import LoginAlertEmail
from apps.communications.emails.theme import get_theme
from apps.communications.models import (
    Email,
    EmailEvent,
    EmailRecipient,
    EmailRecipientStatus,
    EmailStatus,
    InboundEmail,
)
from apps.communications.services.email.email_service import EmailService, Recipient


class LocmemStrategy(DjangoBackendStrategy):
    name: ClassVar[str] = "console"
    backend_path: ClassVar[str] = "django.core.mail.backends.locmem.EmailBackend"
    batch_size: ClassVar[int] = 2


class FlakyStrategy(LocmemStrategy):
    """Fails every address that starts with "bad"."""

    def send_batch(self, messages):
        ok = [m for m in messages if not m.to.startswith("bad")]
        sent = {r.ref: r for r in super().send_batch(ok)}
        return [sent.get(m.ref) or DeliveryResult(ref=m.ref, status=DeliveryStatus.FAILED, error="boom",
                                                  raw={"status_code": 503})
                for m in messages]


def login_alert() -> LoginAlertEmail:
    return LoginAlertEmail(username="ana", device="Firefox 120 on Linux", ip_address="1.2.3.4",
                           login_time="2026-12-09 10:00 UTC", security_link="https://x.test/secure")


class TemplateTests(TestCase):
    def test_every_email_renders_with_text_part(self):
        emails = [
            login_alert(),
            AffiliationConfirmationEmail(username="ana", institute_name="NSU", role="student",
                                         verification_link="https://x.test/verify/1"),
            MembershipApprovalEmail(username="ana", club_name="Chess", visit_link="https://x.test/c"),
            ClubAnnouncementEmail(club_name="Chess", club_link="https://x.test/c", title="Meetup",
                                  message="Line one\n<script>x</script>", sender_name="Bo"),
        ]
        for content in emails:
            rendered = content.render()
            self.assertIn("<!doctype html>", rendered.html)
            self.assertIn("Campus &amp; Clubs", rendered.html)
            self.assertTrue(rendered.text)
            self.assertNotRegex(rendered.text, r"<(p|div|a|table|h1|span)\b")
            self.assertTrue(rendered.text.startswith("Campus & Clubs"))  # no preheader, no <head>
        announcement = emails[-1].render()
        self.assertIn("&lt;script&gt;", announcement.html)
        self.assertIn("https://x.test/secure", emails[0].render().text)

    def test_theme_override_reaches_components(self):
        get_theme.cache_clear()
        try:
            with override_settings(EMAIL_THEME={"tone": {"danger": {"bg": "#123456"}}}):
                get_theme.cache_clear()
                self.assertIn("#123456", login_alert().render().html)
        finally:
            get_theme.cache_clear()

    def test_unknown_theme_token_is_an_error(self):
        with override_settings(EMAIL_THEME={"colour": {}}):
            get_theme.cache_clear()
            with self.assertRaises(KeyError):
                get_theme()
        get_theme.cache_clear()


class StrategySelectionTests(TestCase):
    def test_settings_pick_the_strategy(self):
        with override_settings(EMAIL_DELIVERY_STRATEGY="console"):
            self.assertEqual(get_email_strategy().name, "console")
        with override_settings(EMAIL_DELIVERY_STRATEGY="resend"):
            self.assertEqual(get_email_strategy().name, "resend")


class SendPipelineTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("ana", "ana@example.com", "pw")

    def test_sends_after_commit_and_records_result(self):
        service = EmailService(strategy=LocmemStrategy())
        with self.captureOnCommitCallbacks(execute=True):
            email = service.send(login_alert(), [Recipient("Ana@Example.com", self.user),
                                                 Recipient("ana@example.com")])
            self.assertEqual(len(mail.outbox), 0)  # nothing leaves before commit
        email.refresh_from_db()
        self.assertEqual(email.status, EmailStatus.SENT)
        self.assertEqual(email.recipients.count(), 1)  # same address once
        recipient = email.recipients.get()
        self.assertEqual(recipient.status, EmailRecipientStatus.SENT)
        self.assertTrue(recipient.provider_message_id)
        self.assertEqual(email.provider_message_id, recipient.provider_message_id)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].alternatives[0][1], "text/html")
        self.assertEqual(len(email._raw["calls"]), 1)

    def test_partial_failure_then_retry(self):
        service = EmailService(strategy=FlakyStrategy())
        with self.captureOnCommitCallbacks(execute=True):
            email = service.send(login_alert(), [Recipient(f"{p}{i}@example.com")
                                                 for i in range(3) for p in ("ok", "bad")])
        email.refresh_from_db()
        self.assertEqual(email.status, EmailStatus.PARTIALLY_FAILED)
        self.assertEqual(email.recipients.filter(status=EmailRecipientStatus.FAILED).count(), 3)
        self.assertEqual(len(email._raw["calls"]), 3)  # batch size 2 -> 3 chunks

        sent_before = len(mail.outbox)
        service._strategy = LocmemStrategy()
        with self.captureOnCommitCallbacks(execute=True):
            service.retry_failed(email)
        email.refresh_from_db()
        self.assertEqual(email.status, EmailStatus.SENT)
        self.assertEqual(len(mail.outbox) - sent_before, 3)  # only the failed ones again
        self.assertEqual(set(email.recipients.values_list("attempts", flat=True)), {1, 2})

    @override_settings(EMAIL_SEND_ASYNC=True, CELERY_TASK_ALWAYS_EAGER=True)
    def test_celery_path(self):
        from core.celery import app
        app.conf.task_always_eager = True
        try:
            with mock.patch("apps.communications.services.email.email_service.get_email_strategy",
                            return_value=LocmemStrategy()):
                with self.captureOnCommitCallbacks(execute=True):
                    email = EmailService().send(login_alert(), [Recipient(f"u{i}@example.com") for i in range(5)])
            email.refresh_from_db()
            self.assertEqual(email.status, EmailStatus.SENT)
            self.assertEqual(len(mail.outbox), 5)
        finally:
            app.conf.task_always_eager = False


@override_settings(EMAIL_DELIVERY_STRATEGY="console")
class ClubBroadcastTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", "owner@example.com", "pw")
        self.club = Club.objects.create(name="Chess Club", owner=self.owner)
        Membership.objects.create(user=self.owner, club=self.club)
        self.members = [User.objects.create_user(f"m{i}", f"m{i}@example.com", "pw") for i in range(3)]
        for m in self.members:
            Membership.objects.create(user=m, club=self.club)
        gone = User.objects.create_user("gone", "gone@example.com", "pw")
        from django.utils import timezone
        Membership.objects.create(user=gone, club=self.club, left_at=timezone.now())
        self.url = f"/api/v1/communications/clubs/{self.club.slug}/emails/"

    def test_owner_broadcasts_to_active_members(self):
        client = APIClient()
        client.force_authenticate(self.owner)
        with mock.patch("apps.communications.services.email.email_service.get_email_strategy",
                        return_value=LocmemStrategy()), self.captureOnCommitCallbacks(execute=True):
            response = client.post(self.url, {"subject": "Meetup", "body": "Friday 5pm"}, format="json")
        self.assertEqual(response.status_code, 201, response.content)
        email = Email.objects.get(id=response.json()["data"]["id"])
        self.assertEqual(email.status, EmailStatus.SENT)
        self.assertEqual(sorted(email.recipients.values_list("address", flat=True)),
                         ["m0@example.com", "m1@example.com", "m2@example.com"])
        self.assertEqual(client.get(self.url).status_code, 200)

    def test_plain_member_cannot(self):
        client = APIClient()
        client.force_authenticate(self.members[0])
        response = client.post(self.url, {"subject": "x", "body": "y"}, format="json")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(client.get(self.url).status_code, 403)
        self.assertEqual(client.post(self.url + "preview/", {"subject": "x", "body": "y"}, format="json").status_code, 403)
        self.assertFalse(Email.objects.exists())

    def test_selected_members_with_cc_and_bcc(self):
        client = APIClient()
        client.force_authenticate(self.owner)
        memberships = Membership.objects.filter(user__in=self.members[:2])
        payload = {"subject": "Hi two", "body": "Just you", "member_ids": [str(m.id) for m in memberships],
                   "cc": ["Adviser@outside.test"], "bcc": ["records@outside.test"]}
        with mock.patch("apps.communications.services.email.email_service.get_email_strategy",
                        return_value=LocmemStrategy()), self.captureOnCommitCallbacks(execute=True):
            response = client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 201, response.content)
        email = Email.objects.get(id=response.json()["data"]["id"])
        self.assertEqual(email.sender, self.owner)
        rows = dict(email.recipients.values_list("address", "recipient_type"))
        self.assertEqual(rows, {"m0@example.com": "to", "m1@example.com": "to",
                                "adviser@outside.test": "cc", "records@outside.test": "bcc"})
        self.assertEqual(email.status, EmailStatus.SENT)
        self.assertTrue(all(len(m.to) == 1 for m in mail.outbox))  # nobody sees other addresses

    def test_member_ids_must_be_active_members(self):
        client = APIClient()
        client.force_authenticate(self.owner)
        gone = Membership.objects.get(user__username="gone")
        response = client.post(self.url, {"subject": "x", "body": "y", "member_ids": [str(gone.id)]}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_preview_renders_the_real_template(self):
        client = APIClient()
        client.force_authenticate(self.owner)
        response = client.post(self.url + "preview/", {"subject": "Meetup", "body": "Line 1\n<b>x</b>"}, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        data = response.json()["data"]
        self.assertEqual(data["subject"], "[Chess Club] Meetup")
        self.assertIn("&lt;b&gt;x&lt;/b&gt;", data["html"])
        self.assertIn("Line 1", data["text"])

    def _grant(self, user, *codenames):
        from apps.clubs.models import ClubPermission, Role
        role = Role.objects.create(club=self.club, name="Comms " + "-".join(codenames))
        role.permissions.set(ClubPermission.objects.filter(codename__in=codenames))
        Membership.objects.get(user=user, club=self.club).roles.add(role)

    def test_send_emails_permission_allows_email_only(self):
        member = self.members[0]
        self._grant(member, "emails.send")
        client = APIClient()
        client.force_authenticate(member)
        with mock.patch("apps.communications.services.email.email_service.get_email_strategy",
                        return_value=LocmemStrategy()), self.captureOnCommitCallbacks(execute=True):
            response = client.post(self.url, {"subject": "Hi", "body": "All"}, format="json")
        self.assertEqual(response.status_code, 201, response.content)
        target = self.members[1].username
        kick = client.post(f"/api/v1/clubs/{self.club.id}/members/{target}/kick/", {"reason": ""}, format="json")
        self.assertEqual(kick.status_code, 403, kick.content)

    def test_manage_members_implies_send_emails(self):
        self._grant(self.members[0], "members.manage")
        client = APIClient()
        client.force_authenticate(self.members[0])
        response = client.post(self.url + "preview/", {"subject": "x", "body": "y"}, format="json")
        self.assertEqual(response.status_code, 200, response.content)

    def test_my_emails_list_is_private(self):
        EmailService(strategy=LocmemStrategy()).compose(login_alert(), [Recipient("m0@example.com", self.members[0])])
        client = APIClient()
        client.force_authenticate(self.members[1])
        self.assertEqual(client.get("/api/v1/communications/emails/").json()["count"], 0)
        client.force_authenticate(self.members[0])
        self.assertEqual(client.get("/api/v1/communications/emails/").json()["count"], 1)

    def _send_as(self, user, subject):
        client = APIClient()
        client.force_authenticate(user)
        with mock.patch("apps.communications.services.email.email_service.get_email_strategy",
                        return_value=LocmemStrategy()), self.captureOnCommitCallbacks(execute=True):
            response = client.post(self.url, {"subject": subject, "body": "x"}, format="json")
        self.assertEqual(response.status_code, 201, response.content)
        return response.json()["data"]

    def test_senders_see_their_own_emails_and_admins_see_all(self):
        sender, admin = self.members[0], self.members[1]
        self._grant(sender, "emails.send")
        self._grant(admin, "members.manage")
        mine = self._send_as(sender, "From sender")
        self._send_as(self.owner, "From owner")
        client = APIClient()

        client.force_authenticate(sender)
        rows = client.get(self.url).json()["results"]
        self.assertEqual([r["title"] for r in rows], ["From sender"])
        self.assertEqual(client.get(f"{self.url}{mine['id']}/").status_code, 200)
        other = Email.objects.get(subject__endswith="From owner")
        self.assertEqual(client.get(f"{self.url}{other.id}/").status_code, 404)
        self.assertEqual(client.get(self.url + "stats/").json()["data"]["emails"], 1)

        client.force_authenticate(admin)
        self.assertEqual(client.get(self.url).json()["count"], 2)
        self.assertEqual(client.get(f"{self.url}{other.id}/").status_code, 200)

        client.force_authenticate(self.members[2])
        self.assertEqual(client.get(self.url + "stats/").status_code, 403)
        self.assertEqual(client.get(f"{self.url}{mine['id']}/").status_code, 403)

    def test_stats_count_how_far_each_copy_got(self):
        sent = self._send_as(self.owner, "Stats")
        self.assertEqual(sent["stats"]["total"], 3)
        email = Email.objects.get(id=sent["id"])
        r = list(email.recipients.order_by("address"))
        EmailRecipient.objects.filter(pk=r[0].pk).update(status=EmailRecipientStatus.OPENED)
        EmailRecipient.objects.filter(pk=r[1].pk).update(status=EmailRecipientStatus.DELIVERED)
        EmailRecipient.objects.filter(pk=r[2].pk).update(status=EmailRecipientStatus.BOUNCED)
        client = APIClient()
        client.force_authenticate(self.owner)

        stats = client.get(self.url).json()["results"][0]["stats"]
        self.assertEqual((stats["total"], stats["accepted"], stats["delivered"], stats["opened"], stats["bounced"]),
                         (3, 3, 2, 1, 1))
        self.assertEqual(stats["success_rate"], round(2 / 3, 4))
        self.assertEqual(stats["open_rate"], 0.5)
        self.assertEqual(stats["click_rate"], 0.0)

        detail = client.get(f"{self.url}{email.id}/").json()["data"]
        self.assertEqual(detail["message"], "x")
        self.assertEqual(len(detail["recipients"]), 3)
        self.assertEqual(detail["sender"]["username"], "owner")

        totals = client.get(self.url + "stats/").json()["data"]
        self.assertEqual(totals["emails"], 1)
        self.assertEqual(totals["recipients"]["delivered"], 2)
        self.assertEqual(client.get(self.url + "?status=failed").json()["count"], 0)
        self.assertEqual(client.get(self.url + "?search=stat").json()["count"], 1)


def resend_payload(event_type: str, email_id: str, **data) -> dict:
    return {"type": event_type, "created_at": "2026-12-09T05:00:00.000Z",
            "data": {"email_id": email_id, "to": ["m0@example.com"], "from": "a@x.test",
                     "subject": "Hi", "created_at": "2026-12-09T04:59:00.000Z", **data}}


@override_settings(ANYMAIL={"WEBHOOK_SECRET": "hook:secret", "RESEND_API_KEY": "re_test"})
class WebhookTests(TestCase):
    tracking_url = "/api/v1/communications/anymail/resend/tracking/"
    inbound_url = "/api/v1/communications/anymail/resend/inbound/"

    def setUp(self):
        self.client.defaults["HTTP_AUTHORIZATION"] = "Basic aG9vazpzZWNyZXQ="  # hook:secret
        service = EmailService(strategy=LocmemStrategy())
        self.email = service.compose(login_alert(), [Recipient("m0@example.com")])
        self.recipient = self.email.recipients.get()
        self.recipient.provider_message_id = "re-msg-1"
        self.recipient.status = EmailRecipientStatus.SENT
        self.recipient.save()

    def post(self, url, payload, event_id):
        return self.client.post(url, data=json.dumps(payload), content_type="application/json",
                                HTTP_SVIX_ID=event_id)

    def test_tracking_moves_recipient_forward_once(self):
        self.assertEqual(self.post(self.tracking_url, resend_payload("email.opened", "re-msg-1"), "ev1").status_code, 200)
        self.assertEqual(self.post(self.tracking_url, resend_payload("email.delivered", "re-msg-1"), "ev2").status_code, 200)
        self.assertEqual(self.post(self.tracking_url, resend_payload("email.opened", "re-msg-1"), "ev1").status_code, 200)
        self.recipient.refresh_from_db()
        self.assertEqual(self.recipient.status, EmailRecipientStatus.OPENED)  # late "delivered" didn't win
        self.assertIsNotNone(self.recipient.delivered_at)
        self.assertEqual(EmailEvent.objects.count(), 2)  # the retried ev1 stored once
        event = EmailEvent.objects.get(event_id="ev1")
        self.assertEqual(event.recipient, self.recipient)
        self.assertEqual(event.email, self.email)
        self.assertEqual(event._raw["type"], "email.opened")

    def test_bounce_and_click(self):
        self.post(self.tracking_url, resend_payload("email.clicked", "re-msg-1",
                                                    click={"link": "https://x.test", "userAgent": "UA"}), "c1")
        self.post(self.tracking_url, resend_payload("email.bounced", "re-msg-1",
                                                    bounce={"message": "The recipient's email provider sent a hard bounce message"}), "b1")
        self.recipient.refresh_from_db()
        self.assertEqual(self.recipient.status, EmailRecipientStatus.BOUNCED)
        self.assertIn("hard bounce", self.recipient.last_error)
        self.assertEqual(EmailEvent.objects.get(event_id="c1").click_url, "https://x.test")

    def test_metadata_matches_without_message_id(self):
        self.recipient.provider_message_id = None
        self.recipient.save()
        payload = resend_payload("email.delivered", "re-unknown", headers=[
            {"name": "X-Metadata", "value": json.dumps({"email_id": str(self.email.id),
                                                        "recipient_id": str(self.recipient.id)})}])
        self.post(self.tracking_url, payload, "m1")
        self.recipient.refresh_from_db()
        self.assertEqual(self.recipient.status, EmailRecipientStatus.DELIVERED)
        self.assertEqual(self.recipient.provider_message_id, "re-unknown")

    def test_unmatched_event_is_still_stored(self):
        self.post(self.tracking_url, resend_payload("email.delivered", "nobody"), "u1")
        self.assertIsNone(EmailEvent.objects.get(event_id="u1").recipient)

    def test_wrong_basic_auth_is_rejected(self):
        self.client.defaults["HTTP_AUTHORIZATION"] = "Basic d3Jvbmc6d3Jvbmc="
        self.assertEqual(self.post(self.tracking_url, resend_payload("email.opened", "re-msg-1"), "x").status_code, 400)
        self.assertFalse(EmailEvent.objects.exists())

    def test_inbound_email_is_stored(self):
        received = {
            "object": "email", "id": "in-1", "from": "Sam <sam@outside.test>", "to": ["hello@x.test"],
            "subject": "Question", "text": "Hi there", "html": "<p>Hi there</p>",
            "headers": {"In-Reply-To": "<abc@x.test>"}, "attachments": [], "raw": None,
        }
        response = mock.Mock(status_code=200)
        response.json.return_value = received
        response.raise_for_status.return_value = None
        with mock.patch("anymail.webhooks.resend.requests.get", return_value=response):
            payload = {"type": "email.received", "created_at": "2026-12-09T05:00:00.000Z",
                       "data": {"email_id": "in-1", "from": "sam@outside.test", "to": ["hello@x.test"],
                                "subject": "Question", "attachments": []}}
            self.assertEqual(self.post(self.inbound_url, payload, "in-ev-1").status_code, 200)
            self.post(self.inbound_url, payload, "in-ev-1")
        self.assertEqual(InboundEmail.objects.count(), 1)
        inbound = InboundEmail.objects.get()
        self.assertEqual(inbound.from_address, "sam@outside.test")
        self.assertEqual(inbound.from_name, "Sam")
        self.assertEqual(inbound.to, ["hello@x.test"])
        self.assertEqual(inbound.text, "Hi there")
        self.assertEqual(inbound.in_reply_to, "<abc@x.test>")
        self.assertEqual(inbound._raw["data"]["email_id"], "in-1")


@override_settings(EMAIL_DELIVERY_STRATEGY="console")
class UnitEmailTests(TestCase):
    """Phase 4: email a unit; a unit lead can email only their units."""

    def setUp(self):
        from apps.clubs import units as unit_rules
        from apps.clubs.models import ClubUnit, ClubPreference, UnitMembership, RoleAssignment
        self.owner = User.objects.create_user("uowner", "uowner@example.com", "pw")
        self.club = Club.objects.create(name="Unit Mail Club", owner=self.owner)
        ClubPreference.objects.create(club=self.club, units_enabled=True)
        Membership.objects.create(user=self.owner, club=self.club)
        self.m = {}
        for name in ("lead", "a", "b", "c"):
            u = User.objects.create_user(name, f"{name}@example.com", "pw")
            self.m[name] = Membership.objects.create(user=u, club=self.club)
        self.hr = ClubUnit.objects.create(club=self.club, name="HR")
        self.sub = ClubUnit.objects.create(club=self.club, name="Recruiting", parent=self.hr)
        self.media = ClubUnit.objects.create(club=self.club, name="Media")
        for name, unit in (("lead", self.hr), ("a", self.hr), ("b", self.sub), ("c", self.media)):
            UnitMembership.objects.create(membership=self.m[name], unit=unit)
        RoleAssignment.objects.create(membership=self.m["lead"], role=unit_rules.lead_role_for(self.club),
                                      unit=self.hr)
        self.url = f"/api/v1/communications/clubs/{self.club.slug}/emails/"

    def send(self, user, **payload):
        client = APIClient()
        client.force_authenticate(user)
        with mock.patch("apps.communications.services.email.email_service.get_email_strategy",
                        return_value=LocmemStrategy()), self.captureOnCommitCallbacks(execute=True):
            return client.post(self.url, {"subject": "Hi", "body": "Unit news", **payload}, format="json")

    def test_owner_emails_a_unit_and_its_subunits(self):
        r = self.send(self.owner, unit_ids=[self.hr.pk])
        self.assertEqual(r.status_code, 201, r.content)
        email = Email.objects.get(id=r.json()["data"]["id"])
        self.assertEqual(sorted(email.recipients.values_list("address", flat=True)),
                         ["a@example.com", "b@example.com", "lead@example.com"])
        self.assertEqual(email.audience["kind"], "units")

    def test_lead_emails_only_their_units(self):
        lead = self.m["lead"].user
        self.assertEqual(self.send(lead).status_code, 403)
        self.assertEqual(self.send(lead, unit_ids=[self.media.pk]).status_code, 403)
        r = self.send(lead, unit_ids=[self.sub.pk])
        self.assertEqual(r.status_code, 201, r.content)
        # chosen members must be inside the units
        r = self.send(lead, unit_ids=[self.hr.pk], member_ids=[str(self.m["c"].pk)])
        self.assertEqual(r.status_code, 400)
        # the lead sees their own emails
        client = APIClient()
        client.force_authenticate(lead)
        self.assertEqual(client.get(self.url).status_code, 200)
