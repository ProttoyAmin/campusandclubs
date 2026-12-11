"""What a request tells us about the device behind it."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

from django.http import HttpRequest
from user_agents import parse

from ...models import LoginRecord

#: Long-lived random id per browser, set by core DeviceCookieMiddleware.
DEVICE_COOKIE = "device_id"
DEVICE_COOKIE_MAX_AGE = 60 * 60 * 24 * 365


@dataclass(frozen=True)
class DeviceInfo:
    browser: str
    browser_version: str

    os: str
    os_version: str

    device_family: str
    device_model: str
    device_brand: str
    device_type: LoginRecord.DeviceType

    is_bot: bool
    is_touch_capable: bool
    is_email_client: bool

    @property
    def label(self) -> str:
        """e.g. "Firefox 120 on Linux"."""
        browser = f"{self.browser} {self.browser_version}".strip()
        os_name = f"{self.os} {self.os_version}".strip()
        return f"{browser} on {os_name}".strip() if os_name else browser


def get_device_information(user_agent_string: str) -> DeviceInfo:
    ua = parse(user_agent_string)

    if ua.is_bot:
        device_type = LoginRecord.DeviceType.BOT
    elif ua.is_tablet:
        device_type = LoginRecord.DeviceType.TABLET
    elif ua.is_mobile:
        device_type = LoginRecord.DeviceType.MOBILE
    elif ua.is_pc:
        device_type = LoginRecord.DeviceType.DESKTOP
    else:
        device_type = LoginRecord.DeviceType.OTHER

    return DeviceInfo(
        browser=ua.browser.family or "",
        browser_version=ua.browser.version_string or "",
        os=ua.os.family or "",
        os_version=ua.os.version_string or "",
        device_family=ua.device.family or "",
        device_brand=ua.device.brand or "",
        device_model=ua.device.model or "",
        device_type=device_type,
        is_bot=ua.is_bot,
        is_touch_capable=ua.is_touch_capable,
        is_email_client=ua.is_email_client,
    )


def device_hash(request: HttpRequest) -> str:
    token = getattr(request, "_device_token", None)
    if not token:
        raise ValueError("Device token missing. Ensure DeviceCookieMiddleware is registered.")
    return hashlib.sha256(token.encode()).hexdigest()


def user_agent(request: HttpRequest) -> str:
    return request.META.get("HTTP_USER_AGENT", "")[:512]
