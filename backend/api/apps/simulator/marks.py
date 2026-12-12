"""
How a bot is recognised. Everything a bot makes hangs off its account, so
`bots()` is all wipe_bots needs.
"""
from django.conf import settings
from django.contrib.auth import get_user_model

BOT_EMAIL_DOMAIN = "bots.local"
USERNAME_PREFIX = "bot_"


def bot_password() -> str:
    """One shared password, for signing bots in through the real login form (dev only)."""
    return getattr(settings, "SIMULATOR_BOT_PASSWORD", "sim-bot-pass-2026")


def bot_email(username: str) -> str:
    return f"{username}@{BOT_EMAIL_DOMAIN}"


def bots():
    return get_user_model().objects.filter(email__endswith=f"@{BOT_EMAIL_DOMAIN}")
