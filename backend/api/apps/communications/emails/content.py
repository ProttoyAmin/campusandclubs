"""Typed email content.

Each email is a frozen dataclass: its fields are the template's context, so
a missing or misspelt value is a type error, not a blank in someone's inbox.

    rendered = MembershipApprovalEmail(username=..., club_name=..., ...).render()
    rendered.subject, rendered.html, rendered.text

Adding an email: subclass `EmailContent`, set `template_name`, add fields,
write `subject()`, and make a template that extends emails/base.html (the
core layout, core/templates/emails/base.html). An app keeps its own emails
next to its code: the account emails live in apps/accounts/emails.py with
their templates in apps/accounts/templates/. See docs/design-system.md.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from html import unescape
from typing import Any, ClassVar, Literal

from django.template.loader import TemplateDoesNotExist, render_to_string
from django.utils.html import strip_tags

from .theme import get_theme

ToneName = Literal["neutral", "info", "success", "warning", "danger", "primary"]


@dataclass(frozen=True, slots=True)
class RenderedEmail:
    subject: str
    html: str
    text: str
    template: str
    context: dict[str, Any]


@dataclass(frozen=True)
class EmailContent:
    template_name: ClassVar[str]

    def subject(self) -> str:
        raise NotImplementedError

    def context(self) -> dict[str, Any]:
        """Template variables: the dataclass fields. Override to add more."""
        return asdict(self)

    def render(self) -> RenderedEmail:
        context = self.context()
        full = {**context, "theme": get_theme(), "subject": self.subject()}
        html = render_to_string(self.template_name, full)
        text_template = self.template_name.rsplit(".", 1)[0] + ".txt"
        try:
            text = render_to_string(text_template, full).strip()
        except TemplateDoesNotExist:
            text = html_to_text(html)
        return RenderedEmail(subject=self.subject(), html=html, text=text,
                             template=self.template_name, context=context)


def html_to_text(html: str) -> str:
    """A readable plain-text part from the HTML one: links keep their URL,
    the <head> is dropped, blank lines are collapsed."""
    html = re.sub(r"(?is)<(head|style|script)\b.*?</\1>", "", html)
    html = re.sub(r"(?is)<div data-preheader\b.*?</div>", "", html)
    html = re.sub(r'(?is)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
                  lambda m: f"{strip_tags(m.group(2)).strip()} ({m.group(1)})", html)
    html = re.sub(r"(?i)<br\s*/?>|</(p|div|h[1-6]|tr|li)>", "\n", html)
    text = unescape(strip_tags(html))
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


# ---- the emails ---------------------------------------------------------

@dataclass(frozen=True)
class AffiliationConfirmationEmail(EmailContent):
    template_name: ClassVar[str] = "emails/affiliation_confirmation.html"

    username: str
    institute_name: str
    role: str
    verification_link: str

    def subject(self) -> str:
        return f"Confirm your affiliation with {self.institute_name}"


@dataclass(frozen=True)
class MembershipApprovalEmail(EmailContent):
    template_name: ClassVar[str] = "emails/membership_approval.html"

    username: str
    club_name: str
    visit_link: str

    def subject(self) -> str:
        return f"Application approved for {self.club_name}"


@dataclass(frozen=True)
class ClubAnnouncementEmail(EmailContent):
    """An admin's message to club members. `message` is plain text typed by
    the sender; the template escapes it and keeps its line breaks, so no
    HTML from a user ever reaches an inbox."""
    template_name: ClassVar[str] = "emails/club_announcement.html"

    club_name: str
    club_link: str
    title: str
    message: str
    sender_name: str

    def subject(self) -> str:
        return f"[{self.club_name}] {self.title}"
