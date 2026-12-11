"""The signed-in user's email addresses, through allauth's manage-email flow.

Adding an address sends a code to it; the address is saved once the code
is confirmed. allauth emails the primary address when an address is
removed or the primary changes; we add the "email added" notice.
"""
from __future__ import annotations

from allauth.account import app_settings as account_settings
from allauth.account.adapter import get_adapter as get_account_adapter
from allauth.account.forms import AddEmailForm
from allauth.account.internal.flows import email_verification_by_code as evc
from allauth.account.internal.flows import manage_email
from allauth.account.internal.flows.email_verification import send_verification_email_to_address
from allauth.account.models import EmailAddress
from allauth.core.ratelimit import RateLimited
from rest_framework.exceptions import Throttled, ValidationError

from core.services import BaseService

from ...models import User
from ...repositories import UserRepository
from ..auth.kit import Conflict, check_process_code, consume_rate_limit, form_errors, sensitive_action


class EmailAddressService(BaseService[User, UserRepository]):
    repository_class = UserRepository

    def _serialize(self, user: User) -> list[dict]:
        return [
            {"id": a.id, "email": a.email, "verified": a.verified, "primary": a.primary}
            for a in manage_email.list_email_addresses(self.http_request, user)
        ]

    def _address(self, user: User, email: str) -> EmailAddress:
        try:
            return EmailAddress.objects.get_for_user(user=user, email=email)  # type: ignore[attr-defined]
        except EmailAddress.DoesNotExist:
            raise ValidationError({"email": ["Unknown email address."]})

    def _own_process(self, user: User) -> evc.EmailVerificationProcess | None:
        """The pending code check, but only if it belongs to this user
        (allauth keeps one per session and doesn't check the owner)."""
        process = evc.EmailVerificationProcess.resume(self.http_request)
        if process and process.user is not None and process.user.pk == user.pk:
            return process
        return None

    # ---- reading -----------------------------------------------------------

    def list(self) -> list[dict]:
        return self._serialize(self.require_actor())

    # ---- changes -----------------------------------------------------------

    def add(self, email: str) -> list[dict]:
        user = self.require_actor()
        consume_rate_limit(self.http_request, "manage_email", user=user)

        form = AddEmailForm(data={"email": email}, user=user)
        if not form.is_valid():
            raise ValidationError(form_errors(form))
        with sensitive_action():
            manage_email.add_email(self.http_request, form)
        return self._serialize(user)

    def confirm(self, code: str) -> list[dict]:
        consume_rate_limit(self.http_request, "confirm_code")
        user = self.require_actor()
        process = self._own_process(user)
        if process is None:
            raise Conflict("No pending email verification. It may have expired; request a new code.")

        check_process_code(process, code)
        if not process.email_address.can_set_verified():
            raise ValidationError({"code": ["This email address is already in use."]})

        address = process.finish()
        if not address:
            raise ValidationError({"code": ["Could not verify this email address."]})

        # Tell the account's primary address, unless that's the new one.
        if not address.primary:
            get_account_adapter(self.http_request).send_notification_mail(
                "account/email/email_added", user, {"added_email": address.email}
            )
        return self._serialize(user)

    def resend_code(self, email: str) -> dict:
        user = self.require_actor()
        consume_rate_limit(self.http_request, "manage_email", user=user)

        process = self._own_process(user)
        if process and process.email.lower() == email.lower():
            if not process.can_resend:
                raise Throttled(detail="Too many resends. Wait for the code to expire, then try again.")
            try:
                process.resend()
            except RateLimited:
                raise Throttled(detail="Please wait a few seconds before requesting another code.")
            sent = True
        else:
            # The code check expired or was replaced: start again from the
            # saved unverified address, if there is one.
            address = EmailAddress.objects.filter(user=user, email__iexact=email).first()
            if address is None:
                raise Conflict("This verification has expired. Add the email address again.")
            if address.verified:
                raise ValidationError({"email": ["This email address is already verified."]})
            sent = send_verification_email_to_address(self.http_request, address)

        return {
            "verification_sent": sent,
            "code_expires_in": account_settings.EMAIL_VERIFICATION_BY_CODE_TIMEOUT,
        }

    def remove(self, email: str) -> list[dict]:
        user = self.require_actor()
        consume_rate_limit(self.http_request, "manage_email", user=user)

        try:
            address = EmailAddress.objects.get_for_user(user=user, email=email)  # type: ignore[attr-defined]
        except EmailAddress.DoesNotExist:
            # Not saved yet: it may be the address waiting for its code.
            process = self._own_process(user)
            if process and process.email_address.email.lower() == email.lower():
                process.abort()
                return self._serialize(user)
            raise ValidationError({"email": ["Unknown email address."]})

        if not manage_email.can_delete_email(address):
            raise ValidationError({"email": ["Cannot remove the primary email."]})
        with sensitive_action():
            manage_email.delete_email(self.http_request, address)
        return self._serialize(user)

    def make_primary(self, email: str) -> list[dict]:
        user = self.require_actor()
        consume_rate_limit(self.http_request, "manage_email", user=user)

        address = self._address(user, email)
        if not manage_email.can_mark_as_primary(address):
            raise ValidationError({"email": ["Unverified email cannot be marked primary."]})
        with sensitive_action():
            manage_email.mark_as_primary(self.http_request, address)
        return self._serialize(user)
