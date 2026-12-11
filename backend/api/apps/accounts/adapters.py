"""allauth adapters.

AccountAdapter renders every allauth email (codes, security notices) with
the design system: it adds the email theme to the template context, so the
`*_message.html` templates under apps/accounts/templates/account/email/ and
socialaccount/email/ can extend emails/base.html like every other email.

These emails are sent straight through Django's EMAIL_BACKEND, not the
communications pipeline, on purpose: they carry one-time codes, and the
pipeline stores each email's body in the database.
"""
from __future__ import annotations

import logging
from typing import Any

from allauth.account.adapter import DefaultAccountAdapter
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.template.loader import render_to_string

from core.design import get_email_theme

logger = logging.getLogger(__name__)


class AccountAdapter(DefaultAccountAdapter):

    def render_mail(self, template_prefix: str, email: str | list[str], context: dict[str, Any],
                    headers: dict[str, str] | None = None):
        # The layout reads `theme` for every colour and `subject` for <title>.
        subject = " ".join(render_to_string(f"{template_prefix}_subject.txt", context).splitlines()).strip()
        context = {"theme": get_email_theme(), "subject": subject, **context}
        return super().render_mail(template_prefix, email, context, headers=headers)


class SocialAccountAdapter(DefaultSocialAccountAdapter):

    def populate_user(self, request, sociallogin, data):
        """User has one `name` field; build it from the provider's profile."""
        user = super().populate_user(request, sociallogin, data)
        if not user.name:
            extra = getattr(sociallogin.account, "extra_data", None) or {}
            parts = (data.get("first_name"), data.get("last_name"))
            full = extra.get("name") or " ".join(p for p in parts if p)
            user.name = (full or "").strip()[:150] or None
        return user

    def on_authentication_error(self, request, provider, error=None, exception=None, extra_context=None):
        logger.error(
            "Social auth error: provider=%s error=%s exception=%s extra=%s",
            provider, error, exception, extra_context,
        )
        super().on_authentication_error(request, provider, error=error,
                                        exception=exception, extra_context=extra_context)
