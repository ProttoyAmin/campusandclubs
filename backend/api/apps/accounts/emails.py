"""Account emails we send ourselves (allauth sends the rest, see adapters.py).

Each one is an EmailContent from apps.communications: it goes through the
communications pipeline (recorded, sent by the delivery strategy) and its
template, under apps/accounts/templates/emails/accounts/, extends the core
layout emails/base.html.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from apps.communications.emails.content import EmailContent


@dataclass(frozen=True)
class LoginAlertEmail(EmailContent):
    template_name: ClassVar[str] = "emails/accounts/new_login_alert.html"

    username: str
    device: str
    ip_address: str
    login_time: str
    security_link: str

    def subject(self) -> str:
        return "New sign-in to your account"
