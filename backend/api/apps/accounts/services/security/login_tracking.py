"""Recording each sign-in and warning the user about new devices.

Called from the `user_logged_in` signal (apps/accounts/signals.py), so every
way of signing in (password, code, Google) goes through it.
"""
from __future__ import annotations

import logging
from dataclasses import asdict, dataclass
from typing import Optional

from allauth.core.internal.httpkit import get_client_ip  # honors ALLAUTH_TRUSTED_PROXY_COUNT
from django.conf import settings
from django.http import HttpRequest
from django.utils import timezone

from core.services import BaseService

from ...models import LoginRecord, User
from ...repositories import LoginRecordRepository, UserSessionRepository
from .device import DeviceInfo, device_hash, get_device_information, user_agent

logger = logging.getLogger(__name__)

ALERT_ON_NEW_IP = True      # flip to False if it gets noisy


@dataclass(frozen=True)
class LoginCheck:
    new_device: bool
    new_ip: bool
    first_login: bool
    ip: str | None
    user_agent: str

    @property
    def should_alert(self) -> bool:
        return not self.first_login and (self.new_device or (ALERT_ON_NEW_IP and self.new_ip))


@dataclass(frozen=True, slots=True)
class RecordResult:
    check: LoginCheck
    device: DeviceInfo


class SecurityService(BaseService[LoginRecord, LoginRecordRepository]):
    repository_class = LoginRecordRepository

    def __init__(self, actor: Optional[User] = None, repository: Optional[LoginRecordRepository] = None,
                 session_repository: Optional[UserSessionRepository] = None) -> None:
        super().__init__(actor, repository)
        self.sessions = session_repository or UserSessionRepository()

    def record(self, request: HttpRequest, user: User) -> RecordResult:
        """Save a LoginRecord, register this session in the devices list,
        and say whether the sign-in looks new."""
        hashed = device_hash(request)
        ip = get_client_ip(request)
        ua = user_agent(request)

        records = self.repository.for_user(user)
        check = LoginCheck(
            first_login=not records.exists(),
            new_device=not records.filter(device_hash=hashed).exists(),
            new_ip=ip is not None and not records.filter(ip_address=ip).exists(),
            ip=ip,
            user_agent=ua,
        )

        device = get_device_information(user_agent_string=ua)
        self.repository.create(user=user, device_hash=hashed, ip_address=ip, user_agent=ua, **asdict(device))

        if not request.session.session_key:
            request.session.save()
        self.sessions.upsert(
            session_key=request.session.session_key,
            user=user,
            device_hash=hashed,
            ip_address=ip,
            user_agent=ua,
            browser=device.browser,
            os=device.os,
            device_type=device.device_type,
            last_seen_at=timezone.now(),
        )
        return RecordResult(check=check, device=device)

    def send_login_alert(self, user: User, result: RecordResult) -> None:
        """Email the user about a sign-in from a new device or address."""
        from apps.communications.models import EmailType
        from apps.communications.services.email.email_service import EmailService, Recipient

        from ...emails import LoginAlertEmail

        address = user.get_notification_email()
        if not address:
            logger.info("Login alert skipped: %s has no email address", user.pk)
            return
        content = LoginAlertEmail(
            username=user.username,
            device=result.device.label or "Unknown device",
            ip_address=result.check.ip or "Unavailable",
            login_time=timezone.localtime().strftime("%Y-%m-%d %H:%M %Z"),
            security_link=f"{getattr(settings, 'FRONTEND_URL', '')}/@/settings/account/sessions",
        )
        EmailService(user).send(content, [Recipient(address, user)], type=EmailType.SYSTEM)
