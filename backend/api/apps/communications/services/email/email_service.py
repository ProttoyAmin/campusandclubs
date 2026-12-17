"""Sending email.

Every email goes through the same three steps, whether it's one login alert
or a broadcast to 800 club members:

1. compose   one Email row (subject, rendered HTML + text) and one
             EmailRecipient row per address, status PENDING. Inside the
             caller's transaction.
2. dispatch  once that transaction commits: inline when
             settings.EMAIL_SEND_ASYNC is False, else `send_email_task`.
3. process   split the sendable recipients into chunks of the strategy's
             batch size, send each chunk, record what the provider said,
             then work out the Email's status. With Celery, each chunk is its
             own `send_email_chunk_task`, retried on its own.

Only PENDING and FAILED recipients are ever picked up (and are locked while
sending), so retries never send anyone the same email twice.

How the email leaves (console, Resend, SMTP) is the delivery strategy's
business: see apps/communications/delivery.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Iterable, Optional, Sequence
from uuid import UUID

from django.conf import settings
from django.db import transaction
from django.db.models import Count, QuerySet
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from apps.accounts.models import User
from apps.clubs.models import Club, Membership
from apps.clubs.policies.club import ClubPolicy
from apps.communications.delivery import (
    DeliveryResult,
    EmailDeliveryStrategy,
    OutboundEmail,
    get_email_strategy,
)
from apps.communications.emails import (
    AffiliationConfirmationEmail,
    ClubAnnouncementEmail,
    EmailContent,
    MembershipApprovalEmail,
    RenderedEmail,
)
from apps.communications.models import (
    Email,
    EmailRecipient,
    EmailRecipientStatus,
    EmailRecipientType,
    EmailStatus,
    EmailType,
)
from apps.communications.repositories import EmailRecipientRepository, EmailRepository
from apps.communications.services.email.stats import build_stats, count_expressions
from core.mixins import PolicyMixin
from core.services import BaseService

if TYPE_CHECKING:
    from apps.clubs.models import MembershipApplication
    from apps.institutes.models import InstituteAffiliate

logger = logging.getLogger(__name__)


def send_async() -> bool:
    """Hand sending to Celery? Off unless settings.EMAIL_SEND_ASYNC is set."""
    return bool(getattr(settings, "EMAIL_SEND_ASYNC", False))


@dataclass(frozen=True, slots=True)
class Recipient:
    address: str
    user: Optional[User] = None
    type: str = EmailRecipientType.TO


@dataclass(frozen=True, slots=True)
class ChunkResult:
    sent: int = 0
    failed: int = 0
    #: failed recipients worth another try (provider/network errors)
    retryable_ids: list[int] = field(default_factory=list)


class EmailService(PolicyMixin[ClubPolicy, Club], BaseService[Email, EmailRepository]):
    repository_class = EmailRepository
    policy_class = ClubPolicy

    def __init__(
        self,
        actor: Optional[User] = None,
        repository: Optional[EmailRepository] = None,
        strategy: Optional[EmailDeliveryStrategy] = None,
    ) -> None:
        super().__init__(actor, repository)
        self.recipient_repo = EmailRecipientRepository()
        self._strategy = strategy

    @property
    def strategy(self) -> EmailDeliveryStrategy:
        if self._strategy is None:
            self._strategy = get_email_strategy()
        return self._strategy

    # ==================================================================
    # Reading
    # ==================================================================

    def list_emails(self) -> QuerySet[Email]:
        """Emails the signed-in user sent or received."""
        return self.repository.visible_to(self.require_actor())

    def _visible_club_emails(self, club: Club) -> QuerySet[Email]:
        """The club's emails the actor may see: all of them for the owner and
        admins ("Manage members" / "Administrator"), otherwise only the ones
        they sent. Needs "Send emails" either way."""
        actor = self.require_actor()
        policy = self.policy_for(club)
        self._require_can_email_somewhere(club)
        emails = self.repository.for_club(club)
        if not policy.can_view_all_club_emails().allowed:
            emails = emails.filter(sender=actor)
        return emails

    def list_club_emails(self, club: Club, *, status: Optional[str] = None,
                         search: Optional[str] = None) -> QuerySet[Email]:
        """The list page: newest first, each row with its delivery counts
        annotated (see services/email/stats.py), so no recipient is loaded."""
        emails = self._visible_club_emails(club)
        if status:
            emails = emails.filter(status=status)
        if search:
            emails = emails.filter(subject__icontains=search.strip())
        return (emails.select_related("sender")
                .annotate(**count_expressions("recipients__", name_prefix="stat_"))
                .order_by("-created_at"))

    def get_club_email(self, club: Club, email_id: UUID | str) -> Email:
        """One email with its recipients, for the detail view."""
        emails = (self._visible_club_emails(club)
                  .select_related("sender")
                  .prefetch_related("recipients__user")
                  .annotate(**count_expressions("recipients__", name_prefix="stat_")))
        email = emails.filter(pk=email_id).first()
        if email is None:
            raise NotFound("Email not found.")
        return email

    def club_email_stats(self, club: Club) -> dict[str, Any]:
        """Totals over every email the actor can see in this club."""
        emails = self._visible_club_emails(club)
        recipients = EmailRecipient.objects.filter(email__in=emails.values("pk"))
        counts = recipients.aggregate(**count_expressions())
        by_status = dict(emails.order_by().values_list("status").annotate(n=Count("pk")))
        last = emails.order_by("-created_at").values_list("created_at", flat=True).first()
        return {
            "emails": sum(by_status.values()),
            "emails_by_status": by_status,
            "last_sent_at": last,
            "recipients": build_stats(counts),
        }

    # ==================================================================
    # The emails
    # ==================================================================

    def send_membership_approval(self, application: "MembershipApplication",
                                 reviewer: Optional[User] = None) -> Optional[Email]:
        club, applicant = application.club, application.applicant
        address = applicant.get_notification_email()
        if not address:
            logger.info(
                "Approval email skipped: %s has no email address", applicant.pk)
            return None
        content = MembershipApprovalEmail(
            username=applicant.username,
            club_name=club.name,
            visit_link=f"{settings.FRONTEND_URL}/@/clubs/{club.slug}",
        )
        return self.send(content, [Recipient(address, applicant)], type=EmailType.CLUB, club=club,
                         sender=reviewer)

    def send_affiliate_confirmation_email(self, affiliate: "InstituteAffiliate", email: str) -> Email:
        user: User = affiliate.user
        content = AffiliationConfirmationEmail(
            username=user.username,
            institute_name=affiliate.institute.name,
            role=str(affiliate.role),
            verification_link=f"{settings.FRONTEND_URL}/verify-affiliation/{affiliate.verification_token}/",
        )
        sent = self.send(
            content, [Recipient(email, user)], type=EmailType.SYSTEM)

        from apps.institutes.models.choices import VerificationMethod
        affiliate.verification_method = VerificationMethod.EMAIL
        affiliate.save(update_fields=["verification_method"])
        return sent

    # ------------------------------------------------------------------
    # Who may email whom
    # ------------------------------------------------------------------

    def _actor_membership(self, club: Club) -> Optional[Membership]:
        return (Membership.objects.filter(club=club, user=self.require_actor(), left_at__isnull=True)
                .select_related("club").first())

    def _email_units(self, club: Club) -> list:
        """Units where the actor holds "Send emails" through a unit role (a
        lead included). Empty while Units is off."""
        from apps.clubs import units as unit_rules
        from apps.clubs.models import ClubUnit
        from apps.clubs.modules import is_enabled
        from apps.clubs.permission_registry import Module, PermissionCodename as P
        if not is_enabled(club, Module.UNITS):
            return []
        member = self._actor_membership(club)
        if member is None:
            return []
        units = ClubUnit.objects.filter(club=club, archived_at__isnull=True).select_related("parent")
        return [u for u in units if unit_rules.has_permission_in(member, u, P.EMAILS_SEND)]

    def _require_can_email_somewhere(self, club: Club) -> None:
        """Club-wide "Send emails", or "Send emails" inside at least one unit."""
        decision = self.policy_for(club).can_email_members()
        if not decision.allowed and not self._email_units(club):
            self.authorize(decision)

    def _require_can_email_units(self, club: Club, units: list) -> None:
        """Club-wide "Send emails", or "Send emails" inside every unit picked."""
        decision = self.policy_for(club).can_email_members()
        if decision.allowed:
            return
        allowed = {u.pk for u in self._email_units(club)}
        if not units or any(u.pk not in allowed for u in units):
            self.authorize(decision)

    def _units_of(self, club: Club, unit_ids: Sequence[int | str]) -> list:
        from apps.clubs.models import ClubUnit
        from apps.clubs.modules import is_enabled
        from apps.clubs.permission_registry import Module
        if not is_enabled(club, Module.UNITS):
            raise ValidationError({"unit_ids": ["Units are turned off for this club."]})
        wanted = {int(u) for u in unit_ids}
        units = list(ClubUnit.objects.filter(club=club, pk__in=wanted, archived_at__isnull=True))
        if len(units) != len(wanted):
            raise ValidationError({"unit_ids": ["Some of these units don't exist in this club."]})
        return units

    def preview_club_email(self, club: Club, *, subject: str, body: str) -> "RenderedEmail":
        """The email exactly as members would get it, for the compose dialog."""
        sender = self.require_actor()
        self._require_can_email_somewhere(club)
        return self._announcement(club, sender, subject, body).render()

    def broadcast_to_club(self, club: Club, *, subject: str, body: str,
                          member_ids: Optional[Sequence[UUID | str]] = None,
                          role_ids: Optional[Sequence[UUID |
                                                      int | str]] = None,
                          unit_ids: Optional[Sequence[int | str]] = None,
                          cc: Sequence[str] = (), bcc: Sequence[str] = ()) -> Email:
        """An admin's email to club members, recorded with them as sender.

        To: the active members in `member_ids` (membership ids), or, without
        it, every active member but the sender, narrowed to holders of
        `role_ids` and to members of `unit_ids` (and the units under them)
        when given. cc / bcc: extra addresses that get a copy.

        Club-wide "Send emails" may email anyone. Someone who has it only
        inside units (a lead) must pick `unit_ids`, all of them theirs.

        Every address gets its own copy, so members never see each other's
        addresses. Everyone gets the same email, so Resend sends it in
        batches of 100."""
        sender = self.require_actor()
        units = self._units_of(club, unit_ids) if unit_ids else []
        if units:
            self._require_can_email_units(club, units)
        else:
            self.authorize(self.policy_for(club).can_email_members())

        members = Membership.objects.filter(
            club=club, left_at__isnull=True).select_related("user")
        if units:
            # Members of the picked units and the units under them; chosen
            # members must be among them.
            from apps.clubs import units as unit_rules
            reach = set()
            for unit in units:
                reach |= {unit.pk} | unit_rules.descendant_ids(unit)
            members = members.filter(
                unit_memberships__unit_id__in=reach,
                unit_memberships__unit__archived_at__isnull=True).distinct()
        if member_ids:
            wanted = {str(m) for m in member_ids}
            members = members.filter(id__in=wanted)
            found = {str(m.id) for m in members}
            if missing := wanted - found:
                where = "of these units" if units else "of this club"
                raise ValidationError(
                    {"member_ids": [f"Not active members {where}: {', '.join(sorted(missing))}"]})
        else:
            members = members.exclude(user=sender)
            if role_ids:
                members = members.filter(
                    roles__id__in=list(role_ids)).distinct()


        recipients = [Recipient(address, m.user)
                      for m in members if (address := m.user.get_notification_email())]
        if not recipients:
            raise ValidationError(
                {"detail": "None of these members has an email address."})
        recipients += [Recipient(a, None, EmailRecipientType.CC) for a in cc]
        recipients += [Recipient(a, None, EmailRecipientType.BCC) for a in bcc]

        audience = {
            "kind": "members" if member_ids else ("units" if units else ("roles" if role_ids else "all")),
            "member_ids": [str(m) for m in member_ids or []],
            "role_ids": [str(r) for r in role_ids or []],
            "unit_ids": [str(u.pk) for u in units],
            "cc": list(cc), "bcc": list(bcc),
        }
        return self.send(self._announcement(club, sender, subject, body), recipients, type=EmailType.CLUB,
                         club=club, sender=sender, audience=audience)

    def _announcement(self, club: Club, sender: User, subject: str, body: str) -> ClubAnnouncementEmail:
        return ClubAnnouncementEmail(
            club_name=club.name,
            club_link=f"{settings.FRONTEND_URL}/clubs/{club.slug}",
            title=subject,
            message=body,
            sender_name=getattr(sender, "full_name", "") or sender.username,
        )

    # ==================================================================
    # 1 + 2: compose and dispatch
    # ==================================================================

    def send(self, content: EmailContent, to: Iterable[Recipient], *, type: str = EmailType.SYSTEM,
             club: Optional[Club] = None, sender: Optional[User] = None, subject: Optional[str] = None,
             audience: Optional[dict[str, Any]] = None) -> Email:
        """Compose `content` for `to` and send it once the current transaction
        commits. Returns the Email (QUEUED until then)."""
        email = self.compose(content, to, type=type, club=club, sender=sender, subject=subject,
                             audience=audience)
        self._dispatch(email)
        return email

    def compose(self, content: EmailContent, to: Iterable[Recipient], *, type: str = EmailType.SYSTEM,
                club: Optional[Club] = None, sender: Optional[User] = None, subject: Optional[str] = None,
                audience: Optional[dict[str, Any]] = None) -> Email:
        recipients = _dedupe(to)
        if not recipients:
            raise ValidationError(
                {"detail": "An email needs at least one recipient."})
        rendered = content.render()
        with transaction.atomic():
            email = self.repository.create(
                club=club, sender=sender, type=type,
                subject=(subject or rendered.subject)[:255],
                body=rendered.html, text_body=rendered.text,
                from_email=settings.DEFAULT_FROM_EMAIL or "",
                template=rendered.template, context=_jsonable(
                    rendered.context),
                audience=audience or {}, status=EmailStatus.QUEUED,
            )
            EmailRecipient.objects.bulk_create([
                EmailRecipient(email=email, user=r.user, address=r.address, recipient_type=r.type,
                               status=EmailRecipientStatus.PENDING)
                for r in recipients
            ])
        return email

    def _dispatch(self, email: Email) -> None:
        email_id = str(email.id)
        if send_async():
            from apps.communications.tasks import send_email_task
            transaction.on_commit(
                lambda: send_email_task.delay(email_id), robust=True)
        else:
            transaction.on_commit(lambda: self.process(email_id), robust=True)

    # ==================================================================
    # 3: process (what the Celery tasks call)
    # ==================================================================

    def process(self, email_id: UUID | str) -> Email:
        """Send every sendable recipient of the email: in chunks inline, or
        one Celery task per chunk."""
        email = self.repository.get(id=email_id)
        ids = self.recipient_repo.sendable_ids(email)
        if not ids:
            return self.finalize(email)

        email.status = EmailStatus.SENDING
        email.provider = self.strategy.name
        email.save(update_fields=["status", "provider", "updated_at"])

        size = max(1, self.strategy.batch_size)
        chunks = [ids[i:i + size] for i in range(0, len(ids), size)]
        if send_async():
            from apps.communications.tasks import send_email_chunk_task
            for chunk in chunks:
                send_email_chunk_task.delay(str(email.id), chunk)
            return email
        for chunk in chunks:
            self.process_chunk(email.id, chunk)
        email.refresh_from_db()
        return email

    def process_chunk(self, email_id: UUID | str, recipient_ids: list[int]) -> ChunkResult:
        email = self.repository.get(id=email_id)
        recipients = self.recipient_repo.claim(recipient_ids)
        if not recipients:
            self.finalize(email)
            return ChunkResult()

        messages = [self._outbound(email, r) for r in recipients]
        results = {r.ref: r for r in self.strategy.send_batch(messages)}
        now = timezone.now()
        sent = failed = 0
        retryable: list[int] = []
        for recipient in recipients:
            result = results.get(str(recipient.id)) or DeliveryResult(
                # type: ignore[arg-type]
                ref=str(recipient.id), status="failed", error="No result from the delivery strategy.")
            recipient._raw = _jsonable(result.raw)
            recipient.provider_message_id = result.provider_message_id
            if result.ok:
                sent += 1
                recipient.status = EmailRecipientStatus.SENT
                recipient.sent_at = now
                recipient.last_error = ""
            else:
                failed += 1
                recipient.status = EmailRecipientStatus.FAILED
                recipient.failed_at = now
                recipient.last_error = result.error
                if _retryable(result):
                    retryable.append(recipient.id)
        EmailRecipient.objects.bulk_update(
            recipients, ["status", "sent_at", "failed_at", "last_error", "provider_message_id", "_raw", "updated_at"])

        self._record_call(email.id, list(results.values()))
        self.finalize(email)
        logger.info("Email %s chunk: %d sent, %d failed",
                    email.id, sent, failed)
        return ChunkResult(sent=sent, failed=failed, retryable_ids=retryable)

    def retry_failed(self, email: Email) -> Email:
        """Send again to everyone the email failed for."""
        self._dispatch(email)
        return email

    def finalize(self, email: Email) -> Email:
        """The Email's status from its recipients'."""
        counts = self.recipient_repo.status_counts(email)
        total = sum(counts.values())
        waiting = counts.get(EmailRecipientStatus.PENDING, 0) + \
            counts.get(EmailRecipientStatus.SENDING, 0)
        failed = counts.get(EmailRecipientStatus.FAILED, 0)
        fields = ["status", "updated_at"]
        if waiting:
            status = EmailStatus.SENDING if waiting < total else email.status
        elif failed == total:
            status = EmailStatus.FAILED
        else:
            status = EmailStatus.PARTIALLY_FAILED if failed else EmailStatus.SENT
            if not email.sent_at:
                email.sent_at = timezone.now()
                fields.append("sent_at")
        if total == 1 and not waiting:
            email.provider_message_id = (self.recipient_repo.filter(email=email)
                                         .values_list("provider_message_id", flat=True).first())
            fields.append("provider_message_id")
        email.status = status
        email.save(update_fields=fields)
        return email

    # ---- helpers ------------------------------------------------------

    def _outbound(self, email: Email, recipient: EmailRecipient) -> OutboundEmail:
        return OutboundEmail(
            ref=str(recipient.id),
            to=recipient.address,
            subject=email.subject,
            html=email.body,
            text=email.text_body,
            from_email=email.from_email or None,
            tags=(str(email.type),),
            metadata={"email_id": str(
                email.id), "recipient_id": str(recipient.id)},
        )

    def _record_call(self, email_id: UUID | str, results: list[DeliveryResult]) -> None:
        """Append what the provider returned to Email._raw (each distinct
        response once: a batch call returns one response for 100 messages)."""
        seen: set[str] = set()
        responses: list[Any] = []
        for result in results:
            payload = result.raw.get(
                "esp_response", result.raw) if result.raw else None
            key = repr(payload)
            if payload and key not in seen:
                seen.add(key)
                responses.append(_jsonable(payload))
        entry = {
            "at": timezone.now().isoformat(),
            "strategy": self.strategy.name,
            "results": [{"recipient_id": r.ref, "status": str(r.status), "message_id": r.provider_message_id,
                         "error": r.error} for r in results],
            "responses": responses,
        }
        with transaction.atomic():
            email = Email.objects.select_for_update().get(id=email_id)
            raw = email._raw if isinstance(email._raw, dict) else {}
            raw.setdefault("calls", []).append(entry)
            email._raw = raw
            email.provider_metadata = {
                "strategy": self.strategy.name,
                "calls": len(raw["calls"]),
                "message_ids": [r.provider_message_id for r in results if r.provider_message_id][:100],
            }
            email.save(update_fields=[
                       "_raw", "provider_metadata", "updated_at"])


def _dedupe(recipients: Iterable[Recipient]) -> list[Recipient]:
    seen: set[str] = set()
    unique: list[Recipient] = []
    for r in recipients:
        address = (r.address or "").strip().lower()
        if address and address not in seen:
            seen.add(address)
            unique.append(Recipient(address, r.user, r.type))
    return unique


def _retryable(result: DeliveryResult) -> bool:
    """Provider-side or network errors are worth retrying; a 4xx (bad
    address, unverified domain) will fail the same way again. 429 is a rate
    limit, so it's retried."""
    code = result.raw.get("status_code") if result.raw else None
    return code is None or code == 429 or code >= 500


def _jsonable(value: Any) -> Any:
    import json
    from django.core.serializers.json import DjangoJSONEncoder
    return json.loads(json.dumps(value, cls=DjangoJSONEncoder, default=str))
