"""Email delivery strategies.

    strategy = get_email_strategy()
    results = strategy.send_batch([OutboundEmail(...), ...])

settings.EMAIL_DELIVERY_STRATEGY picks the strategy: "console" (dev),
"resend" (prod) or "smtp". Django's own EMAIL_BACKEND is untouched; allauth
keeps using it for its codes and account notifications (those are never
stored, see apps/accounts/adapters.py).
"""
from importlib import import_module

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from .base import DeliveryResult, DeliveryStatus, EmailDeliveryStrategy, OutboundEmail

STRATEGIES: dict[str, str] = {
    "console": "apps.communications.delivery.backend.ConsoleStrategy",
    "smtp": "apps.communications.delivery.backend.SmtpStrategy",
    "resend": "apps.communications.delivery.resend.ResendStrategy",
}


def get_email_strategy(name: str | None = None) -> EmailDeliveryStrategy:
    name = name or getattr(settings, "EMAIL_DELIVERY_STRATEGY", "console")
    try:
        module_path, cls_name = STRATEGIES[name].rsplit(".", 1)
    except KeyError:
        raise ImproperlyConfigured(
            f"Unknown EMAIL_DELIVERY_STRATEGY {name!r}. Use one of: {', '.join(STRATEGIES)}.") from None
    return getattr(import_module(module_path), cls_name)()


__all__ = ["DeliveryResult", "DeliveryStatus", "EmailDeliveryStrategy", "OutboundEmail",
           "STRATEGIES", "get_email_strategy"]
